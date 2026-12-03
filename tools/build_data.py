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

DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")
SLUG_OK = re.compile(r"[a-z0-9][a-z0-9-]*$")

def jload(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))

def bil(v, what, required_ar=True):
    assert isinstance(v, dict), f"{what}: must be an object with ar/en"
    if required_ar:
        assert str(v.get("ar", "")).strip(), f"{what}: Arabic text is required"
    return {"ar": str(v.get("ar", "")).strip(), "en": str(v.get("en", "") or v.get("ar", "")).strip()}

def build_offers(data):
    """data/offers.json -> assets/offers.js (all offers; the browser hides inactive / expired ones by date)."""
    slugs = {it["slug"] for it in data["items"] if not it.get("hidden")}
    out, seen = [], set()
    for o in jload("offers.json")["offers"]:
        oid = str(o["id"]); assert SLUG_OK.match(oid), f"offer id {oid!r}"
        assert oid not in seen, f"duplicate offer id {oid}"; seen.add(oid)
        title = bil(o["title"], f"offer {oid} title")
        desc = bil(o.get("description") or {"ar": ""}, f"offer {oid} description", required_ar=False)
        items = list(o.get("items") or [])
        for s in items:
            assert s in slugs, f"offer {oid}: unknown or hidden item slug {s!r}"
        pct, price = o.get("discountPercent"), o.get("price")
        assert (pct is None) != (price is None) or (pct is None and price is None), f"offer {oid}: give discountPercent OR price, not both"
        assert pct is not None or price is not None, f"offer {oid}: needs discountPercent or price"
        if pct is not None:
            assert isinstance(pct, (int, float)) and 1 <= pct <= 90, f"offer {oid}: discountPercent must be 1-90"
        if price is not None:
            assert isinstance(price, (int, float)) and price > 0, f"offer {oid}: bad price"
        start, end = o.get("start"), o.get("end")
        assert end and DATE.match(end), f"offer {oid}: 'end' (YYYY-MM-DD) is required so offers can never run forever"
        assert not start or DATE.match(start), f"offer {oid}: bad start date"
        assert not start or start <= end, f"offer {oid}: start is after end"
        out.append({"id": oid, "title": title, "description": desc, "items": items,
                    "discountPercent": pct, "price": price, "start": start or None, "end": end,
                    "active": o.get("active", True) is not False})
    (ROOT / "assets" / "offers.js").write_text(
        "window.OFFERS=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    print(f"offers.js: {len(out)} offers")

def check_projects(data):
    slugs = {it["slug"] for it in data["items"]}
    seen = set()
    for pr in jload("projects.json")["projects"]:
        pid = str(pr["id"]); assert SLUG_OK.match(pid), f"project id {pid!r}"
        assert pid not in seen, f"duplicate project id {pid}"; seen.add(pid)
        bil(pr["title"], f"project {pid} title")
        assert pr.get("photos"), f"project {pid}: needs at least one photo"
        for ph in pr["photos"]:
            assert re.fullmatch(r"assets/projects/[A-Za-z0-9._-]+\.(webp|jpg|jpeg|png)", ph), f"project {pid}: bad photo path {ph!r}"
            assert (ROOT / ph).exists(), f"project {pid}: photo file missing: {ph}"
        for s in pr.get("items") or []:
            assert s in slugs, f"project {pid}: unknown item slug {s!r}"
        assert not pr.get("date") or re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", pr["date"]), f"project {pid}: date must be YYYY-MM or YYYY-MM-DD"
    print(f"projects: {len(seen)}")

def check_reviews_site():
    r = jload("reviews.json")
    assert 1 <= float(r["rating"]) <= 5 and int(r["count"]) >= 1, "reviews.json rating/count"
    for i, rv in enumerate(r.get("reviews") or []):
        assert str(rv.get("name", "")).strip() and str(rv.get("text", "")).strip(), f"review {i}: name and text required"
        assert rv.get("stars") in (1, 2, 3, 4, 5), f"review {i}: stars 1-5"
        assert DATE.match(str(rv.get("date", ""))), f"review {i}: date YYYY-MM-DD"
    s = jload("site.json")
    g = s.get("googleSiteVerification", "")
    assert not g or re.fullmatch(r"[A-Za-z0-9_-]{20,100}", g), "site.json: googleSiteVerification must be just the token (content value), not the whole meta tag"
    d = s.get("customDomain", "")
    assert not d or re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}", d), "site.json: customDomain like www.example.com (no https://)"
    e = s.get("email", "")
    assert not e or re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", e), "site.json: bad email"

def main():
    data = load()
    validate(data)
    build_offers(data); check_projects(data); check_reviews_site()
    ensure_formats(data)
    removed = prune(data)
    out = "window.CATALOG=" + json.dumps(catalog(data), ensure_ascii=False, separators=(",", ":")) + ";"
    (ROOT / "assets" / "catalog.js").write_text(out, encoding="utf-8")
    vis = sum(1 for i in data["items"] if not i.get("hidden"))
    print(f"catalog.js: {vis} visible of {len(data['items'])} items; removed {len(removed)} orphan files")

if __name__ == "__main__":
    main()
