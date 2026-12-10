"""Download a brand's full Shopify catalog (products.json) and save one JSON file.

Usage: python fetch_shopify_catalog.py https://www.example-brand.com catalog.json
Works for any Shopify store that exposes /products.json (most do).
"""
import json, sys, urllib.request

def fetch(base, out):
    products, page = [], 1
    while True:
        url = f"{base.rstrip('/')}/products.json?limit=250&page={page}"
        with urllib.request.urlopen(url, timeout=60) as r:
            batch = json.load(r)["products"]
        if not batch:
            break
        products += batch
        page += 1
    json.dump(products, open(out, "w"), ensure_ascii=False)
    print(f"{len(products)} products -> {out}")

if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2])
