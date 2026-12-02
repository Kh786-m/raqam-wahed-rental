#!/usr/bin/env python3
"""data/items.json (single source of truth, edited by admin.html) -> assets/catalog.js.

Also: makes sure every referenced photo exists as .webp + .jpg, removes photos /
credit entries / OG images that no item references any more (admin 'remove photo',
'delete item'), and keeps assets/credits.json in step. Own uploaded photos have no
credit entry, so they never appear on the credits page.
"""
import json, re, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "assets" / "img"
OG = ROOT / "assets" / "og"

def stem(name):
    return re.sub(r"\.(webp|jpg|jpeg|png)$", "", str(name), flags=re.I)

def load():
    return json.loads((ROOT / "data" / "items.json").read_text(encoding="utf-8"))

def validate(data):
    cats = {c["name"] for c in data["categories"]}
    seen_id, seen_slug = set(), set()
    for it in data["items"]:
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]*", it["slug"]), f"bad slug {it['slug']!r}"
        assert it["slug"] not in seen_slug, f"duplicate slug {it['slug']}"
        assert it["id"] not in seen_id, f"duplicate id {it['id']}"
        seen_slug.add(it["slug"]); seen_id.add(it["id"])
        assert it["name"].strip(), f"item {it['id']} has no Arabic name"
        assert it["cat"] in cats, f"item {it['slug']}: unknown category {it['cat']!r}"
        assert it.get("price") is None or (isinstance(it["price"], int) and it["price"] >= 0), f"bad price {it['slug']}"
        if it.get("img"):
            assert re.fullmatch(r"[A-Za-z0-9._-]+", it["img"]) and "/" not in it["img"], f"bad img {it['img']!r}"

def ensure_formats(data):
    for it in data["items"]:
        if not it.get("img"):
            continue
        s = stem(it["img"])
        w, j = IMG / f"{s}.webp", IMG / f"{s}.jpg"
        if w.exists() and not j.exists():
            Image.open(w).convert("RGB").save(j, "JPEG", quality=85, optimize=True)
        elif j.exists() and not w.exists():
            Image.open(j).convert("RGB").save(w, "WEBP", quality=82, method=6)
        elif not w.exists() and not j.exists():
            raise SystemExit(f"missing photo file for {it['slug']}: {it['img']}")

def catalog(data):
    cat_en = {c["name"]: c["nameEn"] for c in data["categories"]}
    items = []
    for it in data["items"]:
        if it.get("hidden"):
            continue
        items.append({
            "id": it["id"], "name": it["name"], "nameEn": it.get("nameEn") or it["name"], "slug": it["slug"],
            "cat": it["cat"], "catEn": cat_en[it["cat"]], "price": it.get("price"),
            "img": it.get("img") or None, "desc": it.get("desc") or "",
            "descEn": it.get("descEn") or it.get("desc") or "",
        })
    cats = [{"name": c["name"], "nameEn": c["nameEn"], "count": sum(1 for x in items if x["cat"] == c["name"])}
            for c in data["categories"]]
    return {"categories": cats, "items": items}

def prune(data):
    used = {stem(it["img"]) for it in data["items"] if it.get("img")}
    removed = []
    for f in IMG.glob("*"):
        if f.suffix in (".webp", ".jpg") and f.stem not in used:
            f.unlink(); removed.append(f.name)
    slugs = {it["slug"] for it in data["items"]}
    for f in OG.glob("*.jpg"):
        if f.stem not in slugs:
            f.unlink(); removed.append("og/" + f.name)
    # credits: keep only entries whose photo is still referenced
    cp = ROOT / "assets" / "credits.json"
    cred = json.loads(cp.read_text(encoding="utf-8"))
    used_files = {it["img"] for it in data["items"] if it.get("img")}
    before = (len(cred["items"]), len(cred["sources"]))
    cred["items"] = [e for e in cred["items"] if e.get("missing") or e.get("file") in used_files]
    cred["sources"] = [e for e in cred["sources"] if e.get("file") in used_files]
    if before != (len(cred["items"]), len(cred["sources"])):
        cp.write_text(json.dumps(cred, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return removed

def main():
    data = load()
    validate(data)
    ensure_formats(data)
    removed = prune(data)
    out = "window.CATALOG=" + json.dumps(catalog(data), ensure_ascii=False, separators=(",", ":")) + ";"
    (ROOT / "assets" / "catalog.js").write_text(out, encoding="utf-8")
    vis = sum(1 for i in data["items"] if not i.get("hidden"))
    print(f"catalog.js: {vis} visible of {len(data['items'])} items; removed {len(removed)} orphan files")

if __name__ == "__main__":
    main()
