#!/usr/bin/env python3
"""End-to-end test of admin.html with a MOCKED GitHub API. Nothing real is touched.
usage: test_admin.py [shots_dir]
 1. copies the site to a temp dir, seals it with a dummy PIN + dummy token (never committed)
 2. drives the panel in Chromium (mobile + desktop): wrong PIN, right PIN, edit, add, photo, delete...
 3. replays the commits the mock received onto a copy of the repo and runs the real build
"""
import base64, json, os, shutil, subprocess, sys, tempfile, threading, http.server, functools, io, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True)
PIN, WRONG = "246810", "135790"
TOKEN = "github_pat_" + "DUMMYTESTTOKEN0123456789" * 2
REPO = "Kh786-m/raqam-wahed-rental"
res, fail = [], []
def ok(c, m):
    (res if c else fail).append(m); print(("PASS " if c else "FAIL ") + m, flush=True)

tmp = Path(tempfile.mkdtemp(prefix="admin-test-"))
site = tmp / "site"
shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules"))
env = dict(os.environ, RENTAL_ADMIN_PIN=PIN, RENTAL_ADMIN_GH_TOKEN=TOKEN)
subprocess.run(["node", str(ROOT / "tools/seal-admin.mjs"), "--out", str(site / "assets/admin-seal.json")], env=env, check=True, capture_output=True)
sealtxt = (site / "assets/admin-seal.json").read_text()
ok(TOKEN not in sealtxt and PIN not in sealtxt, "sealed blob does not contain the token or PIN in clear")
seal = json.loads(sealtxt)
ok(seal["kdf"] == "PBKDF2-SHA256" and seal["iter"] >= 600000 and seal["alg"] == "AES-256-GCM", f"seal params: {seal['kdf']} {seal['iter']} {seal['alg']}")

# ---- static server
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
class Q(handler.func):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(site)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"

# ---- mocked GitHub
class Repo:
    def __init__(s):
        s.items_text = (ROOT / "data/items.json").read_text()
        s.commits = []          # [{sha,message,tree:[...], items}]
        s.head = "c0"; s.blobs = {}; s.calls = []; s.bad_auth = 0; s.runs = {}; s.race_once = False; s.run_polls = {}
R = Repo()
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,accept,content-type,x-github-api-version", "access-control-allow-methods": "GET,POST,PATCH,OPTIONS"}
def api(route, request):
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers=CORS)
    u = request.url.split("api.github.com", 1)[1]
    path = u.split("?")[0]
    if request.headers.get("authorization") != f"Bearer {TOKEN}": R.bad_auth += 1
    R.calls.append((request.method, path))
    def j(obj, status=200): route.fulfill(status=status, headers=dict(CORS, **{"content-type": "application/json"}), body=json.dumps(obj))
    m = request.method
    if path == f"/repos/{REPO}": return j({"permissions": {"push": True, "admin": False}})
    if path.endswith("/git/ref/heads/main"): return j({"object": {"sha": R.head}})
    mm = re.match(rf"/repos/{REPO}/git/commits/(\w+)$", path)
    if mm and m == "GET": return j({"sha": mm.group(1), "tree": {"sha": "t-" + mm.group(1)}})
    if "/contents/data/items.json" in path:
        txt = R.items_text if R.head == "c0" else R.commits[-1]["items"]
        return route.fulfill(status=200, headers=dict(CORS, **{"content-type": "text/plain"}), body=txt)
    if path.endswith("/git/blobs") and m == "POST":
        b = request.post_data_json; sha = "b%d" % len(R.blobs); R.blobs[sha] = base64.b64decode(b["content"]); return j({"sha": sha}, 201)
    if path.endswith("/git/trees") and m == "POST":
        b = request.post_data_json; R.pending_tree = b["tree"]; return j({"sha": "tree-new"}, 201)
    if path.endswith("/git/commits") and m == "POST":
        b = request.post_data_json; sha = "c%d" % (len(R.commits) + 1)
        items = next(t["content"] for t in R.pending_tree if t["path"] == "data/items.json")
        R.pending = {"sha": sha, "message": b["message"], "tree": R.pending_tree, "items": items, "parent": b["parents"][0]}
        return j({"sha": sha}, 201)
    if path.endswith("/git/refs/heads/main") and m == "PATCH":
        if R.race_once:
            R.race_once = False; return j({"message": "Update is not a fast forward"}, 422)
        R.commits.append(R.pending); R.head = R.pending["sha"]; R.runs[R.head] = time.time(); return j({"object": {"sha": R.head}})
    if path.endswith("/actions/runs"):
        sha = re.search(r"head_sha=(\w+)", request.url).group(1); n = R.run_polls[sha] = R.run_polls.get(sha, 0) + 1
        st = "queued" if n == 1 else "in_progress" if n == 2 else "completed"
        return j({"workflow_runs": [{"status": st, "conclusion": "success" if st == "completed" else None, "html_url": "https://github.com/x/y/actions/runs/1"}]})
    return j({"message": "unmocked " + path}, 404)

def img_bytes(w, h, color):
    im = Image.new("RGB", (w, h), color)
    for x in range(0, w, 40): im.paste((255, 255, 255), (x, 0, x + 10, h))
    b = io.BytesIO(); im.save(b, "JPEG"); return b.getvalue()
photo = tmp / "own-photo.jpg"; photo.write_bytes(img_bytes(3000, 1500, (30, 120, 200)))   # wide 2:1, will be cropped to 4:3

def shot(pg, name):
    if SHOTS: pg.screenshot(path=str(SHOTS / name))

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp, mob in [("mobile", {"width": 390, "height": 844}, True), ("desktop", {"width": 1280, "height": 900}, False)]:
        ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, locale="ar-SA", device_scale_factor=2 if mob else 1)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("response", lambda r: errs.append("404 " + r.url) if r.status == 404 and "api.github" not in r.url and not re.search(r"-m[a-z0-9]{6,}\.webp$", r.url) else None)
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.route("https://api.github.com/**", api)
        pg.add_init_script("window.ADMIN_POLL_MS=30")
        n0 = len(R.calls)
        pg.goto(BASE + "/admin.html", wait_until="networkidle")
        ok(pg.get_attribute("html", "dir") == "rtl" and pg.get_attribute("html", "lang") == "ar", f"{name}: RTL Arabic")
        ok("noindex" in (pg.get_attribute('meta[name=robots]', 'content') or ""), f"{name}: noindex")
        ok(pg.is_visible("#lock") and not pg.is_visible("#app"), f"{name}: PIN screen first, list hidden")
        shot(pg, f"admin-{name}-1-pin.png")
        # wrong PIN
        pg.fill("#pin", WRONG); pg.wait_for_selector("#pinMsg:has-text('غير صحيح')", timeout=8000)
        ok(len(R.calls) == n0, f"{name}: wrong PIN -> decrypt fails, zero GitHub calls")
        ok(pg.is_disabled("#pinBtn") or pg.is_disabled("#pin"), f"{name}: attempt delay locks the form")
        shot(pg, f"admin-{name}-2-wrong.png")
        pg.wait_for_function("!document.getElementById('pin').disabled", timeout=8000)
        # non-digit input is filtered, short PIN rejected
        pg.fill("#pin", "12ab"); ok(pg.input_value("#pin") == "12", f"{name}: PIN field keeps digits only")
        # right PIN
        pg.fill("#pin", PIN); pg.wait_for_selector("#app:not([hidden])", timeout=15000)
        ok(R.bad_auth == 0 and ("GET", f"/repos/{REPO}") in R.calls, f"{name}: right PIN decrypts token; API called with it")
        pg.wait_for_selector(".item")
        n = pg.locator(".item").count(); ok(n == 102, f"{name}: lists all items ({n})")
        # search + filter
        pg.fill("#search", "مولد"); ok(pg.locator(".item").count() >= 12, f"{name}: search")
        pg.fill("#search", ""); pg.select_option("#catFilter", "الضغط والهواء"); ok(pg.locator(".item").count() == 7, f"{name}: category filter -> 7")
        pg.select_option("#catFilter", ""); pg.fill("#search", "Wall concrete saw")
        shot(pg, f"admin-{name}-3-list.png")
        pg.locator(".item").first.click(); pg.wait_for_selector("#sheet:not([hidden])")
        shot(pg, f"admin-{name}-4-edit.png")
        if name == "mobile":
            def open_id(i):
                pg.fill("#search", ""); pg.select_option("#catFilter", "")
                pg.locator(f'.item[data-id="{i}"]').click(); pg.wait_for_selector("#sheet:not([hidden])")
            def published():
                try: pg.wait_for_selector("#sheet", state="hidden", timeout=10000)
                except Exception: print("SHEET MSG:", pg.inner_text("#formMsg"), R.calls[-6:], errs); raise
                pg.wait_for_selector("#status.ok", timeout=20000)
            # --- edit price + description of #2 (with a ref race to test the retry)
            R.race_once = True
            pg.fill("#fPrice", "333"); pg.fill("#fDesc", "وصف جديد للاختبار")
            pg.click("#closeSheet"); open_id(2)
            pg.fill("#fPrice", "333"); pg.fill("#fDesc", "وصف جديد للاختبار")
            pg.click("#saveBtn"); published()
            c = R.commits[-1]
            ok("price 300 -> 333" in c["message"] and "description" in c["message"], f"commit message: {c['message']}")
            ok(any(m == "PATCH" for m, _ in R.calls) and R.race_once is False, "ref race (422) was retried transparently")
            shot(pg, f"admin-{name}-5-published.png")
            ok("ظاهر على الموقع" in pg.inner_text("#status"), f"{name}: Actions status reaches 'published'")
            # --- upload photo to #23 (wide 2:1 -> 4:3 webp+jpg ~1200px)
            open_id(23)
            pg.set_input_files("#photoFile", str(photo)); pg.wait_for_selector("#photoHint:has-text('صورة جديدة')")
            pg.click("#saveBtn"); published()
            c = R.commits[-1]; paths = [t["path"] for t in c["tree"] if t["path"] != "data/items.json"]
            ok(len(paths) == 2 and any(x.endswith(".webp") for x in paths) and any(x.endswith(".jpg") for x in paths), f"photo commit has webp+jpg: {paths}")
            for t in c["tree"]:
                if t["path"].endswith(".jpg"):
                    im = Image.open(io.BytesIO(R.blobs[t["sha"]])); ok(im.size == (1200, 900), f"uploaded jpg resized/cropped to 4:3 1200px: {im.size}")
                if t["path"].endswith(".webp"):
                    im = Image.open(io.BytesIO(R.blobs[t["sha"]])); ok(im.format == "WEBP" and im.size == (1200, 900), "uploaded webp 1200x900")
            # --- remove photo of licensed item #1
            open_id(1)
            pg.click("#photoRemove"); ok("ستُحذف" in pg.inner_text("#photoHint"), f"{name}: remove photo marks removal")
            pg.click("#saveBtn"); published()
            ok("remove photo" in R.commits[-1]["message"], "remove-photo commit message")
            # --- add new item with photo
            pg.fill("#search", ""); pg.click("#addBtn"); pg.wait_for_selector("#sheet:not([hidden])")
            pg.click("#saveBtn"); ok("اسم المعدة" in pg.inner_text("#formMsg"), f"{name}: new item needs a name")
            pg.fill("#fName", "رافعة شوكية تجريبية"); pg.fill("#fNameEn", "Test forklift"); pg.fill("#fPrice", "450"); pg.select_option("#fCat", "معدات إنشائية ورفع")
            pg.fill("#fDesc", "رافعة شوكية للاختبار."); pg.fill("#fDescEn", "A forklift for testing.")
            pg.set_input_files("#photoFile", str(photo)); pg.wait_for_selector("#photoHint:has-text('صورة جديدة')")
            shot(pg, f"admin-{name}-6-add.png")
            pg.click("#saveBtn"); published()
            ok("add" in R.commits[-1]["message"].lower(), "add-item commit message")
            # --- hide #2
            open_id(2); pg.check("#fHidden"); pg.click("#saveBtn"); published()
            pg.fill("#search", "منشار خرسانة للجدران"); ok(pg.locator(".badge").count() >= 1, f"{name}: hidden badge shown")
            shot(pg, f"admin-{name}-7-hidden.png")
            # --- delete the test item with confirm (cancel first)
            pg.fill("#search", "رافعة شوكية تجريبية"); pg.locator(".item").first.click(); pg.click("#delBtn")
            ok(pg.is_visible("#confirm"), f"{name}: delete asks for confirmation")
            shot(pg, f"admin-{name}-8-confirm.png")
            ncom = len(R.commits); pg.click("#cNo"); ok(len(R.commits) == ncom, "cancel -> no commit")
            pg.click("#delBtn"); pg.click("#cYes"); published()
            ok("delete" in R.commits[-1]["message"].lower(), "delete commit message")
            pg.fill("#search", "رافعة شوكية"); ok(pg.locator(".item").count() == 0, f"{name}: deleted item gone from list")
            pg.click("#lockBtn"); ok(pg.is_visible("#lock") and not pg.is_visible("#app"), f"{name}: lock returns to PIN screen")
        else:
            pg.click("#closeSheet"); pg.fill("#search", ""); pg.wait_for_selector(".item"); shot(pg, f"admin-{name}-5-list.png")
        ok(not [e for e in errs if "api.github" not in e and "favicon" not in e and "422" not in e and "404 (File" not in e and "403" not in e], f"{name}: no console errors {errs[:2]}")
        ctx.close()
    # not configured state
    (site / "assets/admin-seal.json").write_text('{"v":1,"configured":false}')
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.goto(BASE + "/admin.html", wait_until="networkidle")
    ok(pg.is_visible("#notcfg") and not pg.is_visible("#lock"), "unconfigured seal -> 'not configured' screen")
    shot(pg, "admin-notconfigured.png")
    b.close()

# ---- replay mock commits on a repo copy and run the real build
rep = tmp / "replay"
shutil.copytree(ROOT, rep, ignore=shutil.ignore_patterns(".git", "__pycache__"))
for c in R.commits:
    for t in c["tree"]:
        if t["path"] == "data/items.json": (rep / "data/items.json").write_text(c["items"])
        else:
            f = rep / t["path"]; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(R.blobs[t["sha"]])
# webp for the first upload only (simulate a browser that could not encode webp): delete one webp
subprocess.run([sys.executable, "tools/build_data.py"], cwd=rep, check=True, capture_output=True)
subprocess.run([sys.executable, "tools/build_site.py"], cwd=rep, check=True, capture_output=True)
data = json.loads((rep / "data/items.json").read_text())
cat = json.loads((rep / "assets/catalog.js").read_text()[15:-1])
ok(len(data["items"]) == 102 and len(cat["items"]) == 101, f"build: 102 items in data, {len(cat['items'])} visible (1 hidden)")
saw = next(i for i in data["items"] if i["slug"] == "wall-concrete-saw")
ok(saw.get("hidden") and not (rep / "item/wall-concrete-saw.html").exists(), "build: hidden item has no page")
ok("/item/wall-concrete-saw.html" not in (rep / "sitemap.xml").read_text(), "build: hidden item not in sitemap")
ok(not (rep / "item/test-forklift.html").exists() and "test-forklift" not in (rep / "sitemap.xml").read_text(), "build: deleted item page+sitemap gone")
ok(not list((rep / "assets/img").glob("test-forklift*")) and not (rep / "assets/og/test-forklift.jpg").exists(), "build: deleted item's photos/OG pruned")
hh = next(i for i in data["items"] if i["slug"] == "handheld-wall-concrete-saw")
ok(hh["img"] is None and not (rep / "assets/img/handheld-wall-concrete-saw.webp").exists(), "build: removed photo file pruned")
cred = (rep / "credits.html").read_text()
ok("DFC_0201" not in cred and "PattayaPatrol" not in cred, "build: removed licensed photo dropped from credits page")
g3 = next(i for i in data["items"] if i["slug"] == "generator-3-kva")
ok(g3["img"].startswith("generator-3-kva-") and (rep / "assets/img" / g3["img"]).exists(), f"build: uploaded photo kept ({g3['img']})")
ok("CC" not in "".join(re.findall(r"<tr><td>مولد كهرباء 3 KVA.*?</tr>", cred)), "build: own upload has no credit row")
ip = rep / "item/handheld-wall-concrete-saw.html"
ok(ip.exists() and "ph" in ip.read_text(), "build: item without photo renders placeholder")
og_ok = (rep / "assets/og/generator-3-kva.jpg").exists(); ok(og_ok, "build: OG image regenerated for item with new photo")
cred_stats = re.search(r"عدد المعدات ذات الصورة: (\d+) من (\d+)", cred)
ok(cred_stats and int(cred_stats.group(2)) == 101, f"build: credits stats follow catalog {cred_stats.groups() if cred_stats else None}")
print(f"\n{len(res)} passed, {len(fail)} failed"); shutil.rmtree(tmp, ignore_errors=True)
sys.exit(1 if fail else 0)
