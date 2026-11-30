"""Multi-source public USFans spreadsheet/catalog aggregator.

Only public listing pages and explicitly published sample JSON are consumed.
The 10,601-row dataset host explicitly limits bulk harvesting beyond its
published JSON; this importer therefore uses only its published sample_skus.
"""
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

OUT = Path("data/products.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; USFansRadar/1.0)"}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)

SOURCES = [
    {"name": "USFans Fashion Spreadsheet", "url": "https://usfansfashion.com/spreadsheet", "kind": "html"},
    {"name": "USFans Sheetz", "url": "https://usfanssheetz.com/es/products", "kind": "html"},
    {"name": "USFans Spreadsheet public sample dataset", "url": "https://usfansspreadsheet.net/data/finds-dataset.json", "kind": "sample_json"},
    {"name": "USFans Fashion Best Selling", "url": "https://usfansfashion.com/", "kind": "html"},
]


def category(name):
    n = name.lower()
    rules = [
        ("Zapatillas", r"shoe|sneaker|jordan|air force|runner|boot|slide|sandal"),
        ("Camisetas", r"shirt|tee|polo|t-shirt"),
        ("Sudaderas", r"hoodie|sweater|sweatshirt"),
        ("Conjuntos", r"set|tracksuit|suit"),
        ("Equipaciones", r"jersey|kit|football|soccer"),
        ("Pantalones", r"pant|jean|trouser"),
        ("Shorts", r"short"),
        ("Chaquetas", r"jacket|coat|vest"),
        ("Relojes", r"watch"),
        ("Bolsos", r"bag|backpack"),
        ("Tecnología", r"tech|iphone|electronic|airpods"),
        ("Mujer", r"women|dress|skirt"),
        ("Accesorios", r"belt|wallet|cap|hat|glasses|bracelet"),
    ]
    for label, pattern in rules:
        if re.search(pattern, n):
            return label
    return "Otros"


def normalize_product(name, url, price=None, image=None, source="", sku=None):
    if not name or len(name.strip()) < 3 or not url:
        return None
    return {
        "id": str(sku or url.rstrip("/").split("/")[-1]),
        "name": re.sub(r"\\s+", " ", name).strip()[:180],
        "category": category(name),
        "price": price,
        "currency": "USD",
        "image": image,
        "url": url,
        "source": source,
        "is_bestseller": False,
        "sales": None,
        "rating": None,
    }


def parse_html_source(source):
    response = SESSION.get(source["url"], timeout=35)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    found = []
    seen = set()

    # Structured product cards are preferred; then generic anchors with a
    # product-like URL and a visible price are considered.
    for a in soup.select("a[href]"):
        href = a.get("href", "").strip()
        absolute = urljoin(source["url"], href)
        text = " ".join(a.get_text(" ", strip=True).split())
        img = a.find("img")
        title = ((img.get("alt", "").strip() if img else "")
                 or a.get("title", "").strip())
        if not title:
            title = re.split(r"\\$\\s?[0-9]|¥\\s?[0-9]|≈\\s*\\$?[0-9]", text)[0].strip()
        price_match = re.search(r"\\$\\s?([0-9]+(?:\\.[0-9]+)?)", text)
        price = float(price_match.group(1)) if price_match else None

        # On spreadsheet pages, cards are linked either to their own product
        # detail page or to a source listing (e.g. w2clinks/Yupoo).
        productish = (
            "/product/" in absolute.lower()
            or "w2clinks.com/" in absolute.lower()
            or "taobao.com/" in absolute.lower()
            or "weidian.com/" in absolute.lower()
            or "1688.com/" in absolute.lower()
            or (price is not None and len(title) > 5 and absolute != source["url"])
        )
        if not productish or not title or absolute in seen:
            continue
        seen.add(absolute)
        image = None
        if img:
            image = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
            if image:
                image = urljoin(source["url"], image)
        item = normalize_product(title, absolute, price, image, source["name"])
        if item:
            found.append(item)
    return found


def parse_sample_json(source):
    response = SESSION.get(source["url"], timeout=35)
    response.raise_for_status()
    payload = response.json()
    found = []
    for row in payload.get("sample_skus", []):
        item = normalize_product(
            row.get("title"),
            row.get("source_url"),
            row.get("price_usd_approx"),
            None,
            source["name"],
            row.get("sku"),
        )
        if item:
            item["price_cny"] = row.get("price_cny")
            item["qc_photo"] = row.get("qc_photo")
            item["last_verified"] = row.get("last_verified") or payload.get("last_verified")
            found.append(item)
    return found, payload.get("last_verified")


def fetch_image(url):
    try:
        response = SESSION.get(url, timeout=18)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for key, value in [("property", "og:image"), ("name", "twitter:image")]:
            meta = soup.find("meta", attrs={key: value})
            if meta and meta.get("content"):
                return urljoin(url, meta["content"])
        img = soup.find("img")
        if img:
            src = img.get("src") or img.get("data-src")
            if src:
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

    merged = {}
    for product in old.get("products", []):
        if product.get("url"):
            merged[product["url"]] = product

    source_status = []
    for source in SOURCES:
        try:
            if source["kind"] == "sample_json":
                rows, stamp = parse_sample_json(source)
            else:
                rows = parse_html_source(source)
                stamp = None
            for product in rows:
                key = product["url"]
                previous = merged.get(key, {})
                for field in ("image", "price", "sales", "rating", "monthly_sales", "monthly_rating"):
                    if product.get(field) is None:
                        product[field] = previous.get(field)
                product["sources"] = sorted(set(previous.get("sources", [previous.get("source")] if previous.get("source") else []) + [source["name"]]))
                merged[key] = product
            source_status.append({"name": source["name"], "url": source["url"], "items_found": len(rows), "last_verified": stamp, "status": "ok"})
            print(f"{source['name']}: {len(rows)} products")
        except Exception as exc:
            source_status.append({"name": source["name"], "url": source["url"], "status": "error", "error": str(exc)[:240]})
            print(f"Source failed: {source['name']}: {exc}")
        time.sleep(1)

    products = list(merged.values())
    # Fill missing images from original product/listing pages in a bounded way.
    missing = [p for p in products if not p.get("image")]
    for product in missing[:15]:
        product["image"] = fetch_image(product["url"])
        time.sleep(0.25)

    if not products:
        raise RuntimeError("No products found; previous catalogue is preserved.")
    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Multi-source public USFans spreadsheet/catalog aggregator",
        "sources": source_status,
        "products": products,
        "notes": (
            "Products are deduplicated by original URL. Independent catalogs are "
            "labelled by source. Monthly sales/ratings are only shown when a source "
            "explicitly publishes monthly metrics. The usfansspreadsheet.net JSON "
            "source is limited to its published sample_skus; no bulk extraction."
        ),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Total: {len(products)} unique products; "
          f"{sum(bool(p.get('image')) for p in products)} with images.")


if __name__ == "__main__":
    main()
