"""Tests for the quote / offers / projects pages, Google reviews badge and SEO prep.
Usage:  python tools/test_new.py BASE_URL [SHOTS_DIR]      (checks the shipped/empty state against a running server)
        python tools/test_new.py --fixtures [PORT]          (builds a temp copy with sample offers/projects/reviews/site data)
"""
import sys, os, re, json, shutil, subprocess, tempfile, time, urllib.parse, datetime
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
res, fail = [], []
def ok(c, m):
    (res if c else fail).append(m); print(('PASS ' if c else 'FAIL ') + m, flush=True)

MAPS = "https://www.google.com/maps/place/?q=place_id:ChIJkxWvKRCtqRURklfcXddbTkQ"
WRITE = "https://search.google.com/local/writereview?placeid=ChIJkxWvKRCtqRURklfcXddbTkQ"
PAGES = [("quote", "ar"), ("quote", "en"), ("offers", "ar"), ("offers", "en"), ("projects", "ar"), ("projects", "en")]
def url(base, kind, lang): return base + ("en/" if lang == "en" else "") + (kind + ".html" if kind else "")

def watch(pg):
    errs, bad = [], []
    pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 and r.url.startswith('http://127.0.0.1') else None)
    return errs, bad

def noscroll(pg, label):
    sw = pg.evaluate("document.documentElement.scrollWidth"); iw = pg.evaluate("window.innerWidth")
    ok(sw <= iw + 1, f'{label}: no horizontal overflow ({sw}<={iw})')

def shipped(base, shots):
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, vp, mob in [('desktop', {'width': 1366, 'height': 900}, False), ('mobile', {'width': 390, 'height': 844}, True)]:
            ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, locale='ar-SA', device_scale_factor=2 if mob else 1)
            ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base.rstrip('/'))
            pg = ctx.new_page(); errs, bad = watch(pg)
            # ---- each new page loads, correct lang/dir, hreflang, empty states
            for kind, lang in PAGES:
                u = url(base, kind, lang); r = pg.goto(u, wait_until='networkidle')
                tag = f'{name} {lang}/{kind}'
                ok(r.status == 200, f'{tag}: 200')
                ok(pg.get_attribute('html', 'lang') == lang and pg.get_attribute('html', 'dir') == ('rtl' if lang == 'ar' else 'ltr'), f'{tag}: lang/dir')
                ok(pg.locator('h1').count() == 1, f'{tag}: one h1')
                ok(pg.locator('link[rel=alternate][hreflang=ar]').count() == 1 and pg.locator('link[rel=alternate][hreflang=en]').count() == 1 and pg.locator('link[rel=canonical]').count() == 1, f'{tag}: canonical+hreflang')
                ok(pg.locator('meta[name=google-site-verification]').count() == 0, f'{tag}: no empty verification meta')
                sw = pg.locator('a.lang-link'); other = 'en' if lang == 'ar' else 'ar'
                href = urllib.parse.urljoin(pg.url, sw.get_attribute('href'))
                ok(href.rstrip('/') == url(base, kind, other).rstrip('/'), f'{tag}: language switch -> {href.replace(base, "/")}')
                brand = urllib.parse.urljoin(pg.url, pg.locator('a.brand').get_attribute('href'))
                ok(brand.rstrip('/') == url(base, '', lang).rstrip('/') or brand == url(base, '', lang) or brand == url(base, 'index', lang), f'{tag}: brand link goes home ({brand})')
                eqh = urllib.parse.urljoin(pg.url, pg.locator('.top-nav a').first.get_attribute('href'))
                ok(eqh.split('#')[0].rstrip('/') in (url(base, '', lang).rstrip('/'), url(base, 'index', lang)) and eqh.endswith('#catalog'), f'{tag}: equipment nav link goes to home catalog ({eqh})')
                for k2 in ('quote', 'offers', 'projects'):
                    ok(pg.locator(f'footer a[href$="{k2}.html"]').count() == 1, f'{tag}: footer link {k2}')
                if not mob:
                    ok(all(pg.locator(f'.top-nav a[href$="{k2}.html"]').count() == 1 for k2 in ('quote', 'offers', 'projects')), f'{tag}: top-nav has 3 new links')
                noscroll(pg, tag)
                if kind == 'offers':
                    ok(pg.locator('#offersEmpty').is_visible() and pg.locator('.offer').count() == 0, f'{tag}: empty state visible, no offers')
                    ok(pg.locator('#offersEmpty a.btn-wa').get_attribute('href').startswith('https://wa.me/966569146444?text='), f'{tag}: bulk-pricing WhatsApp CTA')
                    ok(not re.search(r'\d+\s*(٪|%)', pg.locator('main').inner_text()), f'{tag}: no invented discount numbers')
                    if shots and lang == 'ar': pg.screenshot(path=f'{shots}/offers-{name}.png', full_page=True)
                if kind == 'projects':
                    ok(pg.locator('.soon').is_visible() and pg.locator('.pj').count() == 0 and pg.locator('main img').count() == 0, f'{tag}: empty state, no fake photos')
                    ok('wa.me/966569146444' in pg.locator('.soon a.btn-wa').get_attribute('href'), f'{tag}: WhatsApp CTA')
                    if shots and lang == 'ar': pg.screenshot(path=f'{shots}/our-work-{name}.png', full_page=True)
                if kind == 'quote':
                    ok(pg.locator('#qRegion option').count() == 14, f'{tag}: 13 regions + placeholder ({pg.locator("#qRegion option").count()})')
                    ok(pg.locator('#qMail').count() == 0, f'{tag}: no mailto (no email in data)')
                    ok(pg.evaluate("localStorage.length") == 0, f'{tag}: nothing stored on load')
            ok(not errs, f'{name}: console clean {errs[:3]}'); ok(not bad, f'{name}: no 4xx/5xx {bad[:3]}')

            # ---- home: reviews badge, quick links, add to quote
            for lang in ('ar', 'en'):
                pg.goto(url(base, '', lang), wait_until='networkidle'); tag = f'{name} {lang} home'
                bd = pg.locator('.g-badge .rating'); txt = bd.inner_text()
                ok('4.4' in txt and '45' in txt, f'{tag}: rating badge shows 4.4 / 45 ({txt!r})')
                ok(bd.get_attribute('href') == MAPS and bd.get_attribute('target') == '_blank', f'{tag}: badge links to Maps listing')
                ok(pg.locator('.g-write').get_attribute('href') == WRITE, f'{tag}: write-a-review link')
                ok(pg.locator('.reviews').count() == 0, f'{tag}: no review quotes section (none verified)')
                ld = pg.evaluate("[...document.querySelectorAll('script[type=\"application/ld+json\"]')].map(s=>s.textContent)")
                if lang == 'ar':
                    j = json.loads(ld[0]); ar = j['aggregateRating']
                    ok(ar['ratingValue'] == '4.4' and ar['reviewCount'] == '45', f'{tag}: JSON-LD AggregateRating exactly 4.4/45')
                ok(pg.locator('.quick .qk').count() == 3, f'{tag}: 3 quick links')
                ok(pg.locator('.card .offer-tag').count() == 0, f'{tag}: no offer tags without offers')
                ok(pg.locator('.rating').count() >= 2, f'{tag}: footer rating still present')
                noscroll(pg, tag)
                if shots and lang == 'ar':
                    pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=f'{shots}/home-reviews-badge-{name}.png')
                # add to quote from a card
                ok(pg.evaluate("localStorage.length") == 0, f'{tag}: nothing in localStorage before adding')
                first = pg.locator('.card').first; slug = first.locator('.qadd').get_attribute('data-quote')
                first.locator('.qadd').click(); pg.wait_for_timeout(200)
                ok(json.loads(pg.evaluate("localStorage.getItem('rw_quote')")) == [{'s': slug, 'q': 1}], f'{tag}: card button stores {slug}')
                ok(pg.locator('#toast a').count() == 1 and pg.locator('#toast').inner_text().strip() != '', f'{tag}: toast with open-request link')
                first.locator('.qadd').click(); pg.wait_for_timeout(100)
                ok(len(json.loads(pg.evaluate("localStorage.getItem('rw_quote')"))) == 1, f'{tag}: no duplicate on second click')
                pg.goto(url(base, 'quote', lang), wait_until='networkidle')
                ok(pg.locator('#qSel li').count() == 1 and pg.locator('#qSel li').get_attribute('data-s') == slug, f'{tag}: quote page preloaded with {slug}')
                pg.evaluate("localStorage.clear()")
                # item page button
                pg.goto(url(base, '', lang).rstrip('/') + ('/item/' if lang == 'en' else '/item/') + slug + '.html', wait_until='networkidle')
                pg.locator('#quoteBtn').click(); pg.wait_for_timeout(200)
                ok(json.loads(pg.evaluate("localStorage.getItem('rw_quote')")) == [{'s': slug, 'q': 1}], f'{tag}: item page "add to quote" works')
                pg.evaluate("localStorage.clear()")

            # ---- quote form behaviour (AR then EN)
            for lang in ('ar', 'en'):
                pg.goto(url(base, 'quote', lang), wait_until='networkidle'); tag = f'{name} {lang} quote'
                pg.locator('#qSend').click(); pg.wait_for_timeout(150)
                shown = [i for i in ('qCompany', 'qContact', 'qPhone', 'qRegion', 'qLocation', 'qStart', 'qDays', 'qEquip') if pg.locator(f'#err-{i}').is_visible()]
                ok(len(shown) == 8, f'{tag}: empty submit shows 8 errors {shown}')
                ok(pg.locator('#qStatus.bad').count() == 1, f'{tag}: status says fix fields')
                if shots and lang == 'ar': pg.screenshot(path=f'{shots}/quote-errors-{name}.png', full_page=True)
                pg.fill('#qCompany', 'شركة الأفق للمقاولات' if lang == 'ar' else 'Horizon Contracting')
                pg.fill('#qContact', 'سلطان' if lang == 'ar' else 'Sultan')
                pg.fill('#qPhone', '12345'); pg.select_option('#qRegion', 'تبوك' if False else 'الرياض')
                pg.fill('#qLocation', 'الرياض، حي الملقا' if lang == 'ar' else 'Riyadh, Al-Malqa')
                pg.fill('#qDays', '0'); pg.fill('#qStart', '2020-01-01')
                pg.locator('#qSend').click(); pg.wait_for_timeout(150)
                ok(pg.locator('#err-qPhone').is_visible(), f'{tag}: bad phone rejected')
                ok(pg.locator('#err-qStart').is_visible(), f'{tag}: past start rejected')
                ok(pg.locator('#err-qDays').is_visible(), f'{tag}: zero days rejected')
                # picker: search, category browse
                pg.fill('#qSearch', 'xyzzy-nothing'); pg.wait_for_timeout(250)
                ok(pg.locator('#qResults .qr-hint').count() == 1, f'{tag}: no-match message')
                pg.fill('#qSearch', 'مولد' if lang == 'ar' else 'generator'); pg.wait_for_timeout(250)
                n = pg.locator('#qResults [data-add]').count(); ok(n >= 1, f'{tag}: search finds generators ({n})')
                pg.locator('#qResults [data-add]').nth(0).click(); pg.locator('#qResults [data-add]').nth(1).click()
                ok(pg.locator('#qSel li').count() == 2 and not pg.locator('#err-qEquip').is_visible(), f'{tag}: 2 items selected, equip error cleared')
                pg.locator('#qSel li').first.locator('[data-a=inc]').click(); pg.locator('#qSel li').first.locator('[data-a=inc]').click()
                pg.locator('#qSel li').nth(1).locator('input').fill('5'); pg.locator('#qSel li').nth(1).locator('input').dispatch_event('change')
                pg.locator('#qSel li').nth(1).locator('[data-a=dec]').click()
                ok(pg.locator('#qSel li').first.locator('input').input_value() == '3' and pg.locator('#qSel li').nth(1).locator('input').input_value() == '4', f'{tag}: quantity steppers')
                names = [pg.locator('#qSel li .sn').nth(i).evaluate("e=>e.firstChild.textContent") for i in range(2)]
                pg.select_option('#qCat', index=1); pg.fill('#qSearch', ''); pg.wait_for_timeout(200)
                ok(pg.locator('#qResults [data-add]').count() >= 1, f'{tag}: category browse lists items')
                # valid values
                future = (datetime.datetime.utcnow() + datetime.timedelta(hours=3, days=10)).strftime('%Y-%m-%d')
                pg.fill('#qPhone', '٠٥٦٩١٤٦٤٤٤'); pg.fill('#qStart', future); pg.fill('#qDays', '14'); pg.check('#qVat')
                pg.fill('#qNotes', 'نحتاج مشغّل\nمع التوصيل' if lang == 'ar' else 'Operator needed\nwith delivery')
                with pg.context.expect_page() as pi:
                    pg.locator('#qSend').click()
                npg = pi.value; u = pg.get_attribute('#qSend', 'href'); npg.close()
                ok(u.startswith('https://wa.me/966569146444?text='), f'{tag}: opens wa.me/966569146444')
                msg = urllib.parse.unquote(u.split('text=', 1)[1])
                ok('0569146444' in msg and ('Horizon Contracting' in msg or 'شركة الأفق للمقاولات' in msg), f'{tag}: message has company + normalised phone')
                ok(all(x in msg for x in names) and f'× 3' in msg and f'× 4' in msg, f'{tag}: message lists items with quantities')
                ok(('14' in msg) and (future in msg), f'{tag}: message has start date and duration')
                if lang == 'ar':
                    ok('طلب عرض سعر' in msg and 'المنطقة: الرياض' in msg and 'فاتورة ضريبية: نعم' in msg and 'ملاحظات: نحتاج مشغّل' in msg, f'{tag}: Arabic structured message')
                else:
                    ok('Quote request' in msg and 'Region: Riyadh' in msg and 'VAT invoice needed: Yes' in msg and 'Notes: Operator needed' in msg, f'{tag}: English structured message')
                ok(pg.locator('#qStatus.ok').count() == 1, f'{tag}: success status')
                pg.locator('#qCopy').click(); pg.wait_for_timeout(300)
                clip = pg.evaluate("navigator.clipboard.readText()")
                ok(clip == msg, f'{tag}: copy button copies exactly the WhatsApp message')
                ok(pg.evaluate("localStorage.length") == 1 and 'company' not in pg.evaluate("localStorage.getItem('rw_quote')").lower(), f'{tag}: only the equipment list is stored')
                if shots and lang == 'ar': pg.screenshot(path=f'{shots}/quote-filled-{name}.png', full_page=True)
                pg.reload(wait_until='networkidle')
                ok(pg.locator('#qSel li').count() == 2 and pg.input_value('#qCompany') == '', f'{tag}: reload keeps equipment, not personal data')
                pg.locator('#qClear').click()
                ok(pg.locator('#qSel li').count() == 0 and pg.locator('#qNone').is_visible(), f'{tag}: clear equipment')
                pg.evaluate("localStorage.clear()")
                if lang == 'ar' and shots:
                    pg.goto(url(base, 'quote', 'ar'), wait_until='networkidle'); pg.screenshot(path=f'{shots}/quote-{name}.png', full_page=True)
            # sitemap / robots / verification
            pg.goto(base + 'sitemap.xml'); sm = pg.content()
            ok(all(f'/{k}.html' in sm for k in ('quote', 'offers', 'projects')) and 'en/quote.html' in sm and 'en/offers.html' in sm and 'en/projects.html' in sm, f'{name}: sitemap lists new pages (ar+en)')
            ok(sm.count('<loc>') == 220, f'{name}: sitemap has {sm.count("<loc>")} urls')
            ctx.close()
        b.close()
    rb = urllib.request.urlopen(base + 'robots.txt').read().decode() if False else None

# ---------------------------------------------------------------- fixtures
def fixtures(port):
    tmp = Path(tempfile.mkdtemp(prefix='rw-fixt-'))
    for n in os.listdir(ROOT):
        if n in ('.git', 'node_modules'): continue
        s, d = ROOT / n, tmp / n
        shutil.copytree(s, d) if s.is_dir() else shutil.copy2(s, d)
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).date()
    D = lambda n: (today + datetime.timedelta(days=n)).isoformat()
    items = json.loads((tmp / 'data/items.json').read_text())['items']
    s1, s2, s3 = [i['slug'] for i in items if i.get('price')][:3]
    (tmp / 'data/offers.json').write_text(json.dumps({'offers': [
        {'id': 'active-pct', 'title': {'ar': 'عرض الاختبار الساري', 'en': 'Live test offer'}, 'description': {'ar': 'وصف تجريبي', 'en': 'Test description'}, 'items': [s1, s2], 'discountPercent': 15, 'price': None, 'start': D(-3), 'end': D(5), 'active': True},
        {'id': 'active-price', 'title': {'ar': 'سعر خاص تجريبي', 'en': 'Test special price'}, 'items': [s3], 'price': 99, 'end': D(0), 'active': True},
        {'id': 'expired', 'title': {'ar': 'عرض منتهي', 'en': 'Expired offer'}, 'items': [s3], 'discountPercent': 50, 'start': D(-30), 'end': D(-1), 'active': True},
        {'id': 'future', 'title': {'ar': 'عرض قادم', 'en': 'Future offer'}, 'items': [s3], 'discountPercent': 40, 'start': D(2), 'end': D(9), 'active': True},
        {'id': 'switched-off', 'title': {'ar': 'عرض موقوف', 'en': 'Switched off'}, 'items': [s3], 'discountPercent': 30, 'end': D(9), 'active': False}]}, ensure_ascii=False))
    from PIL import Image
    Image.new('RGB', (800, 600), (200, 120, 40)).save(tmp / 'assets/projects/test-site.jpg', quality=80)
    (tmp / 'data/projects.json').write_text(json.dumps({'projects': [{'id': 'test-site', 'title': {'ar': 'مشروع اختبار', 'en': 'Test project'}, 'city': {'ar': 'تبوك', 'en': 'Tabuk'}, 'date': '2026-11', 'photos': ['assets/projects/test-site.jpg'], 'items': [s1], 'description': {'ar': 'وصف المشروع', 'en': 'Project description'}}]}, ensure_ascii=False))
    (tmp / 'data/reviews.json').write_text(json.dumps({'rating': 4.4, 'count': 45, 'reviews': [
        {'name': 'أحمد', 'stars': 5, 'text': 'خدمة ممتازة وسريعة', 'date': '2026-10-01', 'lang': 'ar'},
        {'name': 'Sara', 'stars': 4, 'text': 'Good equipment, on time.', 'date': '2026-09-15', 'lang': 'en'}]}, ensure_ascii=False))
    tok = 'abcdefghijklmnopqrstuvwxyz0123456789ABCD'
    (tmp / 'data/site.json').write_text(json.dumps({'googleSiteVerification': tok, 'customDomain': 'www.example.sa', 'email': 'sales@example.sa'}))
    r = subprocess.run([sys.executable, 'tools/build_data.py'], cwd=tmp, capture_output=True, text=True); ok(r.returncode == 0, 'fixture build_data ok ' + r.stderr[-200:])
    r = subprocess.run([sys.executable, 'tools/build_site.py'], cwd=tmp, capture_output=True, text=True); ok(r.returncode == 0, 'fixture build_site ok ' + r.stderr[-200:])
    # static assertions
    ok((tmp / 'CNAME').read_text().strip() == 'www.example.sa', 'CNAME written from site.json')
    sm = (tmp / 'sitemap.xml').read_text(); ok('https://www.example.sa/quote.html' in sm and 'github.io' not in sm, 'sitemap uses custom domain')
    ok('Sitemap: https://www.example.sa/sitemap.xml' in (tmp / 'robots.txt').read_text(), 'robots uses custom domain')
    ok('"id": "/"' in (tmp / 'manifest.webmanifest').read_text(), 'manifest id follows custom domain')
    for f in ('index.html', 'en/index.html', 'quote.html', f'item/{s1}.html', 'en/offers.html'):
        h = (tmp / f).read_text(); ok(f'<meta name="google-site-verification" content="{tok}">' in h, f'verification meta present in {f}')
        ok('github.io' not in h.replace('kh786-m.github.io/raqam-wahed-rental/assets', ''), f'{f}: canonical/hreflang on custom domain') if f == 'index.html' else None
    # invalid data is rejected
    bad_cases = {
        'unknown slug': {'id': 'x', 'title': {'ar': 'x'}, 'items': ['nope'], 'discountPercent': 10, 'end': D(3)},
        'no end date': {'id': 'x', 'title': {'ar': 'x'}, 'items': [s1], 'discountPercent': 10},
        'no discount': {'id': 'x', 'title': {'ar': 'x'}, 'items': [s1], 'end': D(3)},
        'both pct and price': {'id': 'x', 'title': {'ar': 'x'}, 'items': [s1], 'discountPercent': 10, 'price': 5, 'end': D(3)}}
    good = (tmp / 'data/offers.json').read_text()
    for name, o in bad_cases.items():
        (tmp / 'data/offers.json').write_text(json.dumps({'offers': [o]}))
        r = subprocess.run([sys.executable, 'tools/build_data.py'], cwd=tmp, capture_output=True, text=True); ok(r.returncode != 0, f'build_data rejects offer: {name}')
    (tmp / 'data/offers.json').write_text(good)
    subprocess.run([sys.executable, 'tools/build_data.py'], cwd=tmp, check=True, capture_output=True)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port)], cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
    base = f'http://127.0.0.1:{port}/'
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for name, vp, mob in [('desktop', {'width': 1366, 'height': 900}, False), ('mobile', {'width': 390, 'height': 844}, True)]:
                ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, locale='ar-SA'); pg = ctx.new_page(); errs, bad = watch(pg)
                pg.goto(base + 'offers.html', wait_until='networkidle')
                ok(pg.locator('.offer').count() == 2, f'{name}: only the 2 live offers show ({pg.locator(".offer").count()})')
                t = pg.locator('main').inner_text()
                ok('عرض الاختبار الساري' in t and 'سعر خاص تجريبي' in t and 'عرض منتهي' not in t and 'عرض قادم' not in t and 'عرض موقوف' not in t, f'{name}: expired / future / switched-off offers hidden')
                ok('خصم 15٪' in t and 'السعر 99' in t, f'{name}: badges show real numbers only')
                ok(pg.locator('#offersEmpty').is_hidden(), f'{name}: empty state hidden')
                ok(pg.locator('.offer a.btn-wa').first.get_attribute('href').startswith('https://wa.me/966569146444?text='), f'{name}: offer WhatsApp CTA')
                link = pg.locator('.offer-items a').first.get_attribute('href'); r = pg.request.get(urllib.parse.urljoin(pg.url, link)); ok(r.status == 200, f'{name}: offer item link resolves {link}')
                noscroll(pg, f'{name} offers')
                if name == 'mobile': pg.screenshot(path=f'{SHOTS}/offers-with-data-mobile.png', full_page=True)
                pg.goto(base + 'en/offers.html', wait_until='networkidle'); t = pg.locator('main').inner_text()
                ok('Live test offer' in t and '15% off' in t and 'Expired offer' not in t, f'{name}: English offers page')
                # catalog badges
                pg.goto(base, wait_until='networkidle')
                tags = pg.locator('.card .offer-tag'); ok(tags.count() == 3, f'{name}: 3 catalog cards badged ({tags.count()})')
                c1 = pg.locator(f'.card:has(a[href$="/{s1}.html"]) .offer-tag'); ok(c1.count() == 1 and c1.inner_text() == 'خصم 15٪', f'{name}: card badge text')
                ok(pg.locator(f'.card:has(a[href*="{s3}"]) .offer-tag').inner_text() == 'عرض خاص', f'{name}: price-offer card badge')
                ok('خصم 15٪' not in ''.join(pg.locator('.card .offer-tag').all_inner_texts()[3:]), f'{name}: badge only on offered items')
                pg.goto(base + f'item/{s1}.html', wait_until='networkidle'); ok(pg.locator('.offer-note').count() == 1 and 'عرض الاختبار الساري' in pg.locator('.offer-note').inner_text(), f'{name}: item page shows offer note')
                pg.goto(base + f'en/item/{s1}.html', wait_until='networkidle'); ok('Live test offer' in pg.locator('.offer-note').inner_text(), f'{name}: EN item page offer note')
                # projects
                pg.goto(base + 'projects.html', wait_until='networkidle')
                ok(pg.locator('.pj').count() == 1 and pg.locator('.soon').count() == 0, f'{name}: project card shown, no empty state')
                ok(pg.locator('.pj img').evaluate("e=>e.complete&&e.naturalWidth>0"), f'{name}: project photo loads')
                ok('مشروع اختبار' in pg.inner_text('.pj') and 'تبوك' in pg.inner_text('.pj') and 'نوفمبر 2026' in pg.inner_text('.pj'), f'{name}: project text/city/date')
                lk = pg.locator('.pj-items a').first.get_attribute('href'); ok(pg.request.get(urllib.parse.urljoin(pg.url, lk)).status == 200, f'{name}: project item link resolves')
                noscroll(pg, f'{name} projects')
                if name == 'mobile': pg.screenshot(path=f'{SHOTS}/our-work-with-data-mobile.png', full_page=True)
                pg.goto(base + 'en/projects.html', wait_until='networkidle')
                ok('Test project' in pg.inner_text('.pj') and 'November 2026' in pg.inner_text('.pj'), f'{name}: EN project')
                ok(pg.locator('.pj img').evaluate("e=>e.complete&&e.naturalWidth>0"), f'{name}: EN project photo loads')
                lk = pg.locator('.pj-items a').first.get_attribute('href'); ok(pg.request.get(urllib.parse.urljoin(pg.url, lk)).status == 200, f'{name}: EN project item link resolves')
                # reviews on home
                for lang in ('ar', 'en'):
                    pg.goto(url(base, '', lang), wait_until='networkidle')
                    ok(pg.locator('.reviews .rv').count() == 2, f'{name} {lang}: 2 review cards')
                    ok('خدمة ممتازة وسريعة' in pg.locator('.reviews').inner_text() and 'Good equipment, on time.' in pg.locator('.reviews').inner_text(), f'{name} {lang}: verbatim quotes')
                    noscroll(pg, f'{name} {lang} home+reviews')
                # mailto
                pg.goto(base + 'quote.html', wait_until='networkidle')
                m = pg.locator('#qMail'); ok(m.count() == 1 and m.get_attribute('href').startswith('mailto:sales@example.sa'), f'{name}: mailto shown when email configured')
                ok(not errs, f'{name}: console clean {errs[:3]}'); ok(not bad, f'{name}: no 4xx/5xx {bad[:3]}')
                ctx.close()
            b.close()
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    import urllib.request
    SHOTS = None
    if sys.argv[1] == '--fixtures':
        SHOTS = sys.argv[3] if len(sys.argv) > 3 else '/tmp'
        fixtures(int(sys.argv[2]) if len(sys.argv) > 2 else 18772)
    else:
        SHOTS = sys.argv[2] if len(sys.argv) > 2 else None
        shipped(sys.argv[1], SHOTS)
    print(f'{len(res)} passed {len(fail)} failed')
    for f in fail: print('FAILED:', f)
    sys.exit(1 if fail else 0)
