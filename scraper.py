"""Refresh public USFans Fashion listings and fill missing product images.

Sales and ratings are recorded only when explicitly published by the source.
"""
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

SOURCE = "https://usfansfashion.com/"
OUT = Path("data/products.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; USFansRadar/1.0)"}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def category(name):
    n = name.lower()
    rules = [
        ("Zapatillas", r"shoe|sneaker|jordan|air force|runner|boot"),
        ("Camisetas", r"shirt|tee|polo|t-shirt"),
        ("Sudaderas", r"hoodie|sweater|sweatshirt"),
        ("Conjuntos", r"set|tracksuit|suit"),
        ("Equipaciones", r"jersey|kit|football|soccer"),
        ("Pantalones", r"pant|jean|trouser"),
        ("Shorts", r"short"),
        ("Chaquetas", r"jacket|coat|vest"),
        ("Relojes", r"watch"),
        ("Bolsos", r"bag|backpack"),
        ("Tecnología", r"tech|iphone|electronic"),
        ("Mujer", r"women|dress|skirt"),
        ("Accesorios", r"belt|wallet|cap|hat|glasses"),
    ]
    for label, pattern in rules:
        if re.search(pattern, n):
            return label
    return "Otros"


def image_from_product_page(url):
    """Get the product's own image from its public detail page."""
    try:
        response = SESSION.get(url, timeout=20)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        og = soup.find("meta", property="og:image")
        if og and og.get("content"):
            return urljoin(url, og["content"])
        for img in soup.find_all("img"):
            src = (img.get("src") or img.get("data-src")
                   or img.get("data-lazy-src") or "")
            if "geilicdn" in src:
                return urljoin(url, src)
    except requests.RequestException as exc:
        print(f"Image lookup failed for {url}: {exc}")
    return None


def main():
    OUT.parent.mkdir(exist_ok=True)
    old = {"products": []}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass

    # Start with known products so a temporary homepage/parser failure never
    # wipes the existing catalogue.
    products = {p["url"]: p for p in old.get("products", []) if p.get("url")}

    response = SESSION.get(SOURCE, timeout=35)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    for a in soup.select("a[href]"):
        href = a.get("href", "")
        if "product" not in href.lower():
            continue
        url = urljoin(SOURCE, href)
        img = a.find("img")
        text = " ".join(a.get_text(" ", strip=True).split())
        name = ((img.get("alt", "").strip() if img else "")
                or re.split(r"\$\s?[0-9]", text)[0].strip())
        if len(name) < 3:
            continue
        price_match = re.search(r"\$\s?([0-9]+(?:\.[0-9]+)?)", text)
        price = float(price_match.group(1)) if price_match else None
        image = None
        if img:
            image = (img.get("src") or img.get("data-src")
                     or img.get("data-lazy-src"))
        sales_match = re.search(r"(\d[\d,]*)\s*(?:sales|sold)", text, re.I)
        rating_match = re.search(r"([0-5](?:\.\d)?)\s*(?:/\s*5|★|stars)", text, re.I)
        previous = products.get(url, {})
        products[url] = {
            "id": previous.get("id") or url.rstrip("/").split("/")[-1],
            "name": name[:180],
            "category": category(name),
            "price": price if price is not None else previous.get("price"),
            "currency": "USD",
            "image": urljoin(SOURCE, image) if image else previous.get("image"),
            "url": url,
            "source": "USFans Fashion",
            "is_bestseller": ("best selling" in text.lower()
                              or "bestseller" in text.lower()
                              or previous.get("is_bestseller", False)),
            "sales": (int(sales_match.group(1).replace(",", ""))
                      if sales_match else previous.get("sales")),
            "rating": (float(rating_match.group(1))
                       if rating_match else previous.get("rating")),
            "monthly_sales": (int(monthly_sales_match.group(1).replace(",", ""))
                              if monthly_sales_match else previous.get("monthly_sales")),
            "monthly_rating": (float(monthly_rating_match.group(1))
                               if monthly_rating_match else previous.get("monthly_rating")),
        }

    # Fetch detail-page images only for products that do not yet have one.
    missing = [p for p in products.values() if not p.get("image")]
    for product in missing[:40]:
        product["image"] = image_from_product_page(product["url"])
        time.sleep(0.35)

    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "source": SOURCE,
        "products": list(products.values()),
        "notes": (
            "Product images are taken from public product pages. Sales and "
            "ratings remain empty unless explicitly published by the source."
        ),
    }
    if not result["products"]:
        raise RuntimeError("No products found; previous catalogue is preserved.")
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Catalog contains {len(result['products'])} products; "
          f"{sum(bool(p.get('image')) for p in result['products'])} have images.")


if __name__ == "__main__":
    main()
