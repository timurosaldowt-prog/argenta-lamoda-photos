"""Fill a Lamoda Seller 'full export' (.xlsx, sheet 'Upload Template') with new descriptions and photo URLs.

Usage: python fill_lamoda_import.py export.xlsx descriptions.json photos_base_url photos_dir out.xlsx
descriptions.json: {"<parent SKU>": "<description text>"}
photos_dir/<SKU>/*.jpg are published at photos_base_url/<SKU>/<file> (e.g. a public GitHub repo, raw links).
Only rows whose parent SKU is in descriptions.json are changed. Columns are found by their #attribute code
in row 3, so the script survives column reordering in future templates.
"""
import json, os, sys, openpyxl

def main(src, desc_json, base, photos_dir, out):
    wb = openpyxl.load_workbook(src); ws = wb["Upload Template"]
    code = {str(ws.cell(3, c).value).split('#')[-1].strip(): c for c in range(1, ws.max_column + 1) if ws.cell(3, c).value}
    img = [code["main_image"]] + [code[f"image_{i}"] for i in range(1, 12) if f"image_{i}" in code]
    desc = json.load(open(desc_json)); changed = 0
    for r in range(4, ws.max_row + 1):
        parent = ws.cell(r, code["supplier_parent_sku"]).value
        if not parent or parent not in desc: continue
        ws.cell(r, code["description"]).value = desc[parent]
        d = os.path.join(photos_dir, parent)
        if os.path.isdir(d):
            files = sorted(f for f in os.listdir(d) if f.lower().endswith('.jpg'))[:len(img)]
            for c in img: ws.cell(r, c).value = None
            for c, f in zip(img, files): ws.cell(r, c).value = f"{base.rstrip('/')}/{parent}/{f}"
        changed += 1
    wb.save(out); print(f"rows changed: {changed} -> {out}")

if __name__ == "__main__":
    main(*sys.argv[1:6])
