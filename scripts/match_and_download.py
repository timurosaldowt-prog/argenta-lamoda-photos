"""Match marketplace SKUs to a Shopify catalog and download every product image.

Usage: python match_and_download.py catalog.json skus.txt out_dir
skus.txt: one parent SKU per line (size suffix after '/' and prefixes like 'ARG-' are stripped).
Writes out_dir/<SKU>/<NN>_<original name> and out_dir/urls.json (SKU -> image URLs, needed to filter shots).
"""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

def norm(s): return s.split('/')[0].upper().replace('ARG-', '').strip()

def main(cat, skus_file, out):
    products = json.load(open(cat))
    idx = {}
    for p in products:
        for v in p["variants"]:
            s = (v.get("sku") or "").upper()
            if s:
                idx.setdefault(s, p); idx.setdefault(s.split('/')[0], p)
        m = re.search(r'-([a-z]+\d+[a-z]?)$', p["handle"])  # handle ending with SKU
        if m: idx.setdefault(m.group(1).upper(), p)
    skus = [norm(l) for l in open(skus_file) if l.strip()]
    urls, missing, jobs = {}, [], []
    for s in skus:
        p = idx.get(s)
        if not p: missing.append(s); continue
        urls[s] = [i["src"].split('?')[0] for i in p["images"]]
        os.makedirs(f"{out}/{s}", exist_ok=True)
        for n, u in enumerate(urls[s], 1):
            jobs.append((u if u.startswith('http') else 'https:' + u, f"{out}/{s}/{n:02d}_{u.split('/')[-1]}"))
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: urllib.request.urlretrieve(*j), jobs))
    json.dump(urls, open(f"{out}/urls.json", "w"), indent=1)
    print(f"matched {len(urls)}, images {len(jobs)}, missing {missing}")

if __name__ == "__main__":
    main(*sys.argv[1:4])
