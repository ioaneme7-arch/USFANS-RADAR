"""Importador inicial del catálogo público. No inventa ventas ni valoraciones."""
import json, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

SOURCE = "https://usfansfashion.com/"
OUT = Path("data/products.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; USFansRadar/1.0)"}

def category(name):
    n=name.lower()
    rules=[("Zapatillas",r"shoe|sneaker|jordan|air force|runner|boot"),("Camisetas",r"shirt|tee|polo|t-shirt"),("Sudaderas",r"hoodie|sweater|sweatshirt"),("Conjuntos",r"set|tracksuit|suit"),("Equipaciones",r"jersey|kit|football|soccer"),("Pantalones",r"pant|jean|trouser"),("Shorts",r"short"),("Chaquetas",r"jacket|coat|vest"),("Relojes",r"watch"),("Bolsos",r"bag|backpack"),("Tecnología",r"tech|iphone|electronic"),("Mujer",r"women|dress|skirt"),("Accesorios",r"belt|wallet|cap|hat|glasses")]
    for c,pat in rules:
        if re.search(pat,n): return c
    return "Otros"

def main():
    response=requests.get(SOURCE,headers=HEADERS,timeout=40)
    response.raise_for_status()
    soup=BeautifulSoup(response.text,"html.parser")
    found={}
    for a in soup.select("a[href]"):
        href=a.get("href","")
        if "product" not in href.lower(): continue
        img=a.find("img")
        text=" ".join(a.get_text(" ",strip=True).split())
        name=(img.get("alt","").strip() if img else "") or re.split(r"\$\s?[0-9]",text)[0].strip()
        if len(name)<3: continue
        price_match=re.search(r"\$\s?([0-9]+(?:\.[0-9]+)?)",text)
        price=float(price_match.group(1)) if price_match else None
        image=(img.get("src") or img.get("data-src")) if img else None
        url=urljoin(SOURCE,href)
        sales_match=re.search(r"(\d[\d,]*)\s*(?:sales|sold)",text,re.I)
        rating_match=re.search(r"([0-5](?:\.\d)?)\s*(?:/\s*5|★|stars)",text,re.I)
        found[url]={"id":url.rstrip("/").split("/")[-1],"name":name[:180],"category":category(name),"price":price,"currency":"USD","image":urljoin(SOURCE,image) if image else None,"url":url,"source":"USFans Fashion","is_bestseller":("best selling" in text.lower() or "bestseller" in text.lower()),"sales":int(sales_match.group(1).replace(",","")) if sales_match else None,"rating":float(rating_match.group(1)) if rating_match else None}
    products=list(found.values())
    if not products:
        raise RuntimeError("No se reconocieron productos; se conserva el catálogo anterior.")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"updated_at":datetime.now(timezone.utc).isoformat(),"source":SOURCE,"products":products,"notes":"Ventas y valoraciones quedan vacías cuando la fuente no las publica."},ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Actualizados {len(products)} productos.")

if __name__=="__main__": main()
