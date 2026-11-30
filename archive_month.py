"""Create a monthly archive on the first run of each new month (UTC).

Only explicitly monthly metrics are used for monthly leaderboards. Generic sales
counts and lifetime star ratings are not treated as monthly statistics.
"""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

DATA = Path("data/products.json")
MONTHLY = Path("data/monthly")
INDEX = MONTHLY / "index.json"


def main():
    now = datetime.now(timezone.utc)
    if now.day != 1 or not DATA.exists():
        print("Not the first day of the month; no archive action needed.")
        return

    previous = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    archive_path = MONTHLY / f"{previous}.json"
    if archive_path.exists():
        print(f"Archive {previous} already exists.")
        return

    catalog = json.loads(DATA.read_text(encoding="utf-8"))
    products = catalog.get("products", [])
    archive = {
        "month": previous,
        "month_label": previous,
        "captured_at": now.isoformat(),
        "source": catalog.get("source"),
        "products": products,
        "top_selling": sorted(
            [p for p in products if isinstance(p.get("monthly_sales"), (int, float))],
            key=lambda p: p["monthly_sales"], reverse=True
        ),
        "top_rated": sorted(
            [p for p in products if isinstance(p.get("monthly_rating"), (int, float))],
            key=lambda p: p["monthly_rating"], reverse=True
        ),
        "note": (
            "Monthly archive captured at month rollover. Monthly leaderboards "
            "include only metrics explicitly reported for that month by the source. "
            "Lifetime sales or overall ratings are not substituted."
        ),
    }
    MONTHLY.mkdir(parents=True, exist_ok=True)
    archive_path.write_text(json.dumps(archive, ensure_ascii=False, indent=2), encoding="utf-8")

    index = {"months": []}
    if INDEX.exists():
        try:
            index = json.loads(INDEX.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    months = set(index.get("months", []))
    months.add(previous)
    index["months"] = sorted(months, reverse=True)
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Archived month {previous}: {len(products)} products.")


if __name__ == "__main__":
    main()
