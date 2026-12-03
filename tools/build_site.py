#!/usr/bin/env python3
"""Generate static AR/EN pages, item pages, sitemap, and OG images."""
import json, html, re, shutil, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://kh786-m.github.io/raqam-wahed-rental"
WA = "966569146444"
PHONE_DISPLAY = "0569146444"  # WhatsApp / call
PHONE2_DISPLAY = "0545444125"  # additional call number (Google Business listing)
PHONE2 = "966545444125"
# Official Google Business / Maps listing (kgmid /g/11ghnc3639, confirmed)
MAPS_PLACE_ID = "ChIJkxWvKRCtqRURklfcXddbTkQ"
MAPS_URL = f"https://www.google.com/maps/place/?q=place_id:{MAPS_PLACE_ID}"
MAPS_DIR = f"https://www.google.com/maps/dir/?api=1&destination_place_id={MAPS_PLACE_ID}&destination=28.3927878,36.5753092"
MAPS_EMBED = "https://maps.google.com/maps?q=28.3927878,36.5753092&z=16&output=embed"
MAPS_SHARE = "https://share.google/VcTwJnJGtpsQ3RVZp"
LAT, LNG = 28.3927878, 36.5753092
ADDR_AR = "شارع الثلاثين، الفيصلية الجنوبية، تبوك 47911، المملكة العربية السعودية"
ADDR_EN = "30th Street, Al-Faisaliyyah Al-Janubiyah, Tabuk 47911, Saudi Arabia"
DISTRICT_AR, DISTRICT_EN = "الفيصلية الجنوبية", "Al-Faisaliyyah Al-Janubiyah"
PLUS = "9HVG+44"
RATING, REVIEW_N = "4.4", 45
# From Khaled's ZATCA VAT certificate (do not upload the certificate; do not use the Riyadh registered address).
LEGAL_NAME = "شركة رقم واحد للمقاولات"
CR_NO = "1009099827"
VAT_NO = "312528871700003"
# Full weekly hours were not visible in the limited Maps view; only current status was shown.
# Do not invent a weekly table.

CATALOG = json.loads((ROOT/"assets/catalog.js").read_text()[len("window.CATALOG="):-1])
ITEMS, CATS = CATALOG["items"], CATALOG["categories"]
OG_CACHE_FILE = ROOT/"data"/"og-cache.json"
OG_CACHE = json.loads(OG_CACHE_FILE.read_text()) if OG_CACHE_FILE.exists() else {}

def esc(s):
    return html.escape(s or "", quote=True)

def prefix(depth):
    return "../" * depth

UI = {
"ar": dict(lang="ar", dir="rtl", locale="ar_SA",
    brand="رقم واحد", brandSub="تأجير المعدات الصناعية", brandFull="رقم واحد لتأجير المعدات الصناعية",
    navEquip="المعدات", navAbout="من نحن", navTerms="الشروط", navContact="تواصل معنا",
    wa="واتساب", cart="السلة", call="اتصال", skip="انتقل إلى المعدات",
    heroEyebrow="في جميع مناطق المملكة العربية السعودية",
    heroH1="رقم واحد | تأجير المعدات الصناعية",
    heroLead="أكثر من 100 معدة صناعية للإيجار اليومي في جميع مناطق المملكة. اختر المعدة وحدد أيام الإيجار، وأرسل طلبك على واتساب. نخدم جميع مناطق المملكة، والتوصيل خارج تبوك حسب الاتفاق. مشغّل متخصص عند الحاجة.",
    browse="تصفّح المعدات", waUs="راسلنا على واتساب", callDirect="اتصال مباشر",
    statItems="معدة للإيجار", statCats="قسم متخصص",
    regionStat="كل المناطق", regionStatLabel="المملكة العربية السعودية", opStat="إضافة عند طلب مشغّل",
    searchPh="ابحث: مولد، هيلتي، كمبروسر، سقالة…", searchSr="ابحث عن معدة",
    sortSr="الترتيب", sortDef="الترتيب الافتراضي", sortAsc="السعر: من الأقل", sortDesc="السعر: من الأعلى",
    catPrev="الأقسام السابقة", catNext="الأقسام التالية",
    empty="ما لقينا معدة بهذا الاسم.", emptyWa="اسألنا على واتساب عن المعدة",
    how="كيف يتم الإيجار؟",
    step1="اختر المعدة وحدّد تاريخ البداية والنهاية — يُحتسب اليوم الأول واليوم الأخير.",
    step2="أضف مشغّل المعدة (+50% من قيمة الإيجار) إن احتجت. نخدم جميع مناطق المملكة، والتوصيل خارج تبوك حسب الاتفاق. التوصيل داخل تبوك 100 ر.س للطلب.",
    step3="اضغط «اطلب عبر واتساب» وتصلنا رسالة جاهزة بالتفاصيل، ونؤكد معك السعر والتوفّر.",
    notePrices="الأسعار المعروضة للإيجار اليومي وتقديرية، ويتم تأكيدها عند التواصل. المعدات المصنّفة «معدة + عامل» سعرها حسب الطلب.",
    vat="الأسعار غير شاملة ضريبة القيمة المضافة 15٪",
    later="يُضاف لاحقاً",
    legal="الاسم النظامي",
    contact="تواصل معنا", contactLead="رقم واحد لتأجير المعدات الصناعية — نخدم جميع مناطق المملكة العربية السعودية",
    city="المقر / الفرع", cityVal="تبوك، المملكة العربية السعودية",
    serviceArea="مناطق الخدمة", serviceAreaVal="جميع مناطق المملكة العربية السعودية",
    district="الحي / العنوان", hours="ساعات العمل", hoursVal="تُعرض ساعات العمل وتحديثاتها على صفحة خرائط Google.",
    hoursNote="عند مراجعة الصفحة ظهر أنها تُفتح يوم الخميس الساعة 6:00 ص، والجدول الأسبوعي الكامل على الخرائط.",
    phone="هاتف", cr="السجل التجاري", vatId="الرقم الضريبي",
    plusCode="رمز Plus Code", mapsBtn="عرض على الخريطة", dirBtn="الاتجاهات",
    ratingLbl="تقييم جوجل", reviews="مراجعة", openMaps="صفحة النشاط على خرائط Google",
    copy="© 2026 رقم واحد لتأجير المعدات الصناعية. جميع الحقوق محفوظة.",
    noscript="يلزم تفعيل جافاسكربت لعرض المعدات. للطلب تواصل واتساب:",
    aboutTitle="من نحن | رقم واحد لتأجير المعدات الصناعية",
    aboutDesc="رقم واحد لتأجير المعدات الصناعية في جميع مناطق المملكة العربية السعودية: معدات البناء والهدم والطاقة للإيجار اليومي، والطلب عبر واتساب. المقر في تبوك.",
    termsTitle="الشروط والأحكام | رقم واحد لتأجير المعدات الصناعية",
    termsDesc="شروط تأجير المعدات الصناعية لدى رقم واحد في جميع مناطق المملكة: التوصيل، المسؤولية عن الضرر، التأخير، والعربون يُحدد لاحقاً.",
    privacyTitle="سياسة الخصوصية | رقم واحد لتأجير المعدات الصناعية",
    privacyDesc="موقع رقم واحد موقع ثابت لا يخزّن طلبات العملاء. الطلب يُرسل عبر واتساب فقط.",
    homeTitle="رقم واحد | تأجير المعدات الصناعية في المملكة العربية السعودية — مولدات، كمبروسرات، معدات هدم وبناء",
    homeDesc="رقم واحد لتأجير المعدات الصناعية في جميع مناطق المملكة العربية السعودية: أكثر من 100 معدة للإيجار اليومي — مولدات كهرباء، كمبروسرات، معدات هدم وتكسير، لحام، سقالات ورافعات. نخدم جميع مناطق المملكة، والتوصيل خارج تبوك حسب الاتفاق. اطلب عبر واتساب 0569146444.",
    crumbHome="الرئيسية", back="العودة إلى المعدات", share="شارك", related="معدات مشابهة",
    perDay="ر.س / اليوم", onReq="السعر حسب الطلب", order="اطلب هذه المعدة",
    ogTitle="رقم واحد | تأجير المعدات الصناعية — جميع مناطق السعودية",
    mapsHoursLink="فتح ساعات العمل على الخرائط",
    langSelf="العربية", langOther="English",
    footerAbout="من نحن", footerTerms="الشروط والأحكام", footerPrivacy="سياسة الخصوصية",
    footerCredits="مصادر الصور",
    creditsTitle="مصادر الصور | رقم واحد لتأجير المعدات الصناعية",
    creditsDesc="مؤلف ورخصة ومصدر كل صورة معدات مستخدمة في موقع رقم واحد.",
),
"en": dict(lang="en", dir="ltr", locale="en_SA",
    brand="Raqam Wahed", brandSub="Industrial Equipment Rental", brandFull="Raqam Wahed Industrial Equipment Rental",
    navEquip="Equipment", navAbout="About", navTerms="Terms", navContact="Contact",
    wa="WhatsApp", cart="Cart", call="Call", skip="Skip to equipment",
    heroEyebrow="Across all regions of Saudi Arabia",
    heroH1="Raqam Wahed | Industrial Equipment Rental",
    heroLead="100+ industrial machines for daily hire across all regions of Saudi Arabia. Pick an item, choose your dates, and send the order on WhatsApp. We serve the whole Kingdom; delivery outside Tabuk is by agreement. An operator is available when you need one.",
    browse="Browse equipment", waUs="Message us on WhatsApp", callDirect="Call now",
    statItems="items for rent", statCats="categories",
    regionStat="All regions", regionStatLabel="of Saudi Arabia", opStat="added when you request an operator",
    searchPh="Search: generator, Hilti, compressor, scaffold…", searchSr="Search equipment",
    sortSr="Sort", sortDef="Default order", sortAsc="Price: low to high", sortDesc="Price: high to low",
    catPrev="Previous categories", catNext="Next categories",
    empty="No equipment matched that search.", emptyWa="Ask us about this item on WhatsApp",
    how="How rental works",
    step1="Choose the equipment and set start and end dates — the first and last days are both counted.",
    step2="Add an equipment operator (+50% of the rental) if you need one. We serve all regions of Saudi Arabia; delivery outside Tabuk is by agreement. Delivery within Tabuk is 100 SAR per order.",
    step3="Tap “Order via WhatsApp” to send us a ready message with the details; we will confirm price and availability.",
    notePrices="Daily prices shown are estimates and are confirmed when we speak. Items listed as “equipment + operator” are priced on request.",
    vat="Prices exclude 15% VAT",
    later="To be added later",
    legal="Legal name",
    contact="Contact us", contactLead="Raqam Wahed Industrial Equipment Rental — we serve all regions of Saudi Arabia",
    city="Headquarters / branch", cityVal="Tabuk, Saudi Arabia",
    serviceArea="Service area", serviceAreaVal="All regions of Saudi Arabia",
    district="District / address", hours="Working hours", hoursVal="Opening hours and any updates are shown on the Google Maps listing.",
    hoursNote="When we checked the listing, it showed Thursday opening at 6:00 a.m. See Google Maps for the full weekly schedule.",
    phone="Phone", cr="Commercial registration", vatId="VAT number",
    plusCode="Plus Code", mapsBtn="View on the map", dirBtn="Directions",
    ratingLbl="Google rating", reviews="reviews", openMaps="Google Maps listing",
    copy="© 2026 Raqam Wahed Industrial Equipment Rental. All rights reserved.",
    noscript="JavaScript is required to view the catalog. To order, WhatsApp:",
    aboutTitle="About | Raqam Wahed Industrial Equipment Rental",
    aboutDesc="Raqam Wahed (Number One) Industrial Equipment Rental across all regions of Saudi Arabia: construction, demolition and power equipment for daily hire, ordered via WhatsApp. Headquarters in Tabuk.",
    termsTitle="Terms | Raqam Wahed Industrial Equipment Rental",
    termsDesc="Industrial equipment rental terms for Raqam Wahed across Saudi Arabia: delivery, damage responsibility, late return, and deposit to be determined later.",
    privacyTitle="Privacy policy | Raqam Wahed Industrial Equipment Rental",
    privacyDesc="This is a static site and does not store customer orders. Orders are sent via WhatsApp only.",
    homeTitle="Raqam Wahed | Industrial Equipment Rental in Saudi Arabia — generators, compressors, demolition tools",
    homeDesc="Raqam Wahed Industrial Equipment Rental across all regions of Saudi Arabia: 100+ items for daily hire — generators, compressors, demolition tools, welding, scaffolding and lifts. We serve the whole Kingdom; delivery outside Tabuk is by agreement. Order on WhatsApp 0569146444.",
    crumbHome="Home", back="Back to equipment", share="Share", related="Similar equipment",
    perDay="SAR / day", onReq="Price on request", order="Order this item",
    ogTitle="Raqam Wahed | Industrial Equipment Rental — all regions of Saudi Arabia",
    mapsHoursLink="Open hours on Google Maps",
    langSelf="English", langOther="العربية",
    footerAbout="About", footerTerms="Terms", footerPrivacy="Privacy policy",
    footerCredits="Image credits",
    creditsTitle="Image credits | Raqam Wahed Industrial Equipment Rental",
    creditsDesc="Author, license and source for each equipment photo used on the Raqam Wahed site.",
)}

def alt_url(lang, kind, slug=None):
    if lang=="ar":
        if kind=="home": return f"{SITE}/"
        if kind=="item": return f"{SITE}/item/{slug}.html"
        return f"{SITE}/{kind}.html"
    else:
        if kind=="home": return f"{SITE}/en/"
        if kind=="item": return f"{SITE}/en/item/{slug}.html"
        return f"{SITE}/en/{kind}.html"

def hreflang(lang, kind, slug=None):
    ar, en = alt_url("ar", kind, slug), alt_url("en", kind, slug)
    cur = ar if lang=="ar" else en
    return f'''<link rel="canonical" href="{cur}">
<link rel="alternate" hreflang="ar" href="{ar}">
<link rel="alternate" hreflang="en" href="{en}">
<link rel="alternate" hreflang="x-default" href="{ar}">'''

def head(ui, title, desc, canonical, depth, og_image=None, og_title=None, extra=""):
    p=prefix(depth)
    og_image = og_image or f"{SITE}/og.png"
    og_title = og_title or title
    loc = "ar_SA" if ui["lang"]=="ar" else "en_SA"
    return f'''<!doctype html>
<html lang="{ui['lang']}" dir="{ui['dir']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#0f172a">
{hreflang(ui['lang'], 'home') if False else ''}''' + extra + f'''
<link rel="icon" href="{p}favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{p}manifest.webmanifest">
<link rel="apple-touch-icon" href="{p}assets/icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{esc(ui['brand'])}">
<meta name="mobile-web-app-capable" content="yes">
<meta property="og:type" content="website">
<meta property="og:locale" content="{loc}">
<meta property="og:site_name" content="{esc(ui['brand']+' | '+ui['brandSub'])}">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="{p}assets/fonts/cairo-arabic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{p}assets/style.css">
</head>
'''

def lang_switch(ui, depth, kind, slug=None):
    other = "en" if ui["lang"]=="ar" else "ar"
    href = alt_url(other, kind, slug)
    # relative
    if ui["lang"]=="ar":
        rel = {"home":"en/","about":"en/about.html","terms":"en/terms.html","privacy":"en/privacy.html"}.get(kind, f"../en/item/{slug}.html" if kind=="item" and depth==1 else f"../../en/item/{slug}.html")
        if kind=="item" and depth==1: rel=f"../en/item/{slug}.html"
    else:
        rel = {"home":"../","about":"../about.html","terms":"../terms.html","privacy":"../privacy.html"}.get(kind, f"../../item/{slug}.html" if kind=="item" else "../")
        if kind=="item": rel=f"../../item/{slug}.html"
    label = "English" if ui["lang"]=="ar" else "العربية"
    hrefl = "en" if ui["lang"]=="ar" else "ar"
    return f'<a class="lang-link" href="{rel}" lang="{hrefl}" hreflang="{hrefl}">{label}</a>'

def header(ui, depth, current, has_cart=False, slug=None):
    p=prefix(depth)
    home = p if ui["lang"]=="ar" else f"{p}en/"
    if ui["lang"]=="ar":
        eq, ab, te, co = f"{p}#catalog", f"{p}about.html", f"{p}terms.html", f"{p}#contact"
        if current in ("about","terms","privacy","item"):
            eq, co = f"{p}#catalog".replace("#", "index.html#") if depth==0 else f"{p}index.html#catalog", f"{p}index.html#contact" if depth>=1 or current!="home" else f"{p}#contact"
            if depth==0 and current!="home":
                eq, co = "index.html#catalog", "index.html#contact"
            if depth==1:
                eq, co = "../index.html#catalog", "../index.html#contact"
            if depth==2:
                eq, co = "../../index.html#catalog", "../../index.html#contact"
        if current=="home":
            eq, co = "#catalog", "#contact"
            ab, te = "about.html", "terms.html"
        elif depth==0:
            ab, te = "about.html", "terms.html"
        elif depth==1:
            ab, te = "../about.html", "../terms.html"
        else:
            ab, te = "../../about.html", "../../terms.html"
    else:
        if current=="home":
            eq, ab, te, co, home = "#catalog", "about.html", "terms.html", "#contact", "./"
        elif depth==1:
            eq, ab, te, co, home = "./#catalog" if current!="item" else "./index.html#catalog", "about.html", "terms.html", "./#contact" if current!="item" else "index.html#contact", "./"
            if current in ("about","terms","privacy"):
                eq, co, home = "index.html#catalog", "index.html#contact", "./"
        else:  # en/item
            eq, ab, te, co, home = "../index.html#catalog", "../about.html", "../terms.html", "../index.html#contact", "../"
    def nav(href, key, label):
        cur=' aria-current="page"' if current==key else ''
        return f'<a href="{href}"{cur}>{esc(label)}</a>'
    cart = f'<button class="btn btn-cart" id="openCart" type="button" aria-label="{esc(ui["cart"])}">{esc(ui["cart"])} <span class="badge" id="cartCount">0</span></button>\n' if has_cart else ""
    kind = current if current in ("home","about","terms","privacy","item") else "home"
    return f'''<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="{home}" aria-label="{esc(ui['brandFull'])}">
      <span class="logo" aria-hidden="true">١</span>
      <span class="brand-t"><b>{esc(ui['brand'])}</b><small>{esc(ui['brandSub'])}</small></span>
    </a>
    <nav class="top-nav" aria-label="nav">
      {nav(eq,'catalog' if current=='home' else '', ui['navEquip'])}
      {nav(ab,'about', ui['navAbout'])}
      {nav(te,'terms', ui['navTerms'])}
      {nav(co,'contact' if current=='home' else '', ui['navContact'])}
    </nav>
    <div class="top-act">
      {lang_switch(ui, depth, kind, slug)}
      <a class="btn btn-ghost hide-sm" href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>
      <a class="btn btn-ghost hide-sm" href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a>
      <a class="btn btn-wa" href="https://wa.me/{WA}" target="_blank" rel="noopener">{esc(ui['wa'])}</a>
      {cart}    </div>
  </div>
</header>
'''

def footer(ui, depth):
    p=prefix(depth)
    if ui["lang"]=="ar":
        if depth==0:
            a,t,pr,cr = "about.html","terms.html","privacy.html","credits.html"
        elif depth==1:
            a,t,pr,cr = "../about.html","../terms.html","../privacy.html","../credits.html"
        else:
            a,t,pr,cr = "../../about.html","../../terms.html","../../privacy.html","../../credits.html"
        addr, dist, city = ADDR_AR, DISTRICT_AR+" — "+ADDR_AR, ui["cityVal"]
        maps_hl = MAPS_URL
        embed = MAPS_EMBED+"&hl=ar"
    else:
        if depth==1:
            a,t,pr,cr = "about.html","terms.html","privacy.html","credits.html"
        else:
            a,t,pr,cr = "../about.html","../terms.html","../privacy.html","../credits.html"
        addr, dist, city = ADDR_EN, DISTRICT_EN+" — "+ADDR_EN, ui["cityVal"]
        maps_hl = MAPS_URL
        embed = MAPS_EMBED+"&hl=en"
    rating_html = f'''<div class="rating-box">
        <a class="rating" href="{maps_hl}" target="_blank" rel="noopener">
          <strong>{RATING}</strong> <span>★ {esc(ui['ratingLbl'])}</span>
          <small>({REVIEW_N} {esc(ui['reviews'])})</small>
        </a>
        <div class="foot-btns map-btns">
          <a class="btn btn-primary" href="{maps_hl}" target="_blank" rel="noopener">{esc(ui['mapsBtn'])}</a>
          <a class="btn btn-ghost-d btn-dir" href="{MAPS_DIR}" target="_blank" rel="noopener">{esc(ui['dirBtn'])}</a>
        </div>
      </div>'''
    return f'''
<footer id="contact" class="foot">
  <div class="wrap foot-in">
    <div>
      <h2>{esc(ui['contact'])}</h2>
      <p class="foot-lead">{esc(ui['contactLead'])}</p>
      <div class="foot-btns">
        <a class="btn btn-wa" href="https://wa.me/{WA}" target="_blank" rel="noopener">{esc(ui['wa'])}</a>
        <a class="btn btn-primary" href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>
        <a class="btn btn-ghost-d" href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a>
      </div>
      {rating_html}
      <nav class="foot-links" aria-label="pages">
        <a href="{a}">{esc(ui['footerAbout'])}</a>
        <a href="{t}">{esc(ui['footerTerms'])}</a>
        <a href="{pr}">{esc(ui['footerPrivacy'])}</a>
        <a href="{cr}">{esc(ui['footerCredits'])}</a>
      </nav>
    </div>
    <div>
      <dl class="info">
        <div><dt>{esc(ui['serviceArea'])}</dt><dd>{esc(ui['serviceAreaVal'])}</dd></div>
        <div><dt>{esc(ui['city'])}</dt><dd>{esc(city)}</dd></div>
        <div><dt>{esc(ui['district'])}</dt><dd>{esc(addr)}</dd></div>
        <div><dt>{esc(ui['plusCode'])}</dt><dd dir="ltr">{PLUS}</dd></div>
        <div><dt>{esc(ui['hours'])}</dt><dd>{esc(ui['hoursVal'])} <a href="{maps_hl}" target="_blank" rel="noopener">{esc(ui['mapsHoursLink'])}</a></dd></div>
        <div><dt>{esc(ui['phone'])}</dt><dd><a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> · <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a></dd></div>
        <div><dt>{esc(ui['legal'])}</dt><dd>{esc(LEGAL_NAME)}</dd></div>
        <div><dt>{esc(ui['cr'])}</dt><dd dir="ltr">{CR_NO}</dd></div>
        <div><dt>{esc(ui['vatId'])}</dt><dd dir="ltr">{VAT_NO}</dd></div>
      </dl>
      <p class="vat-note foot-vat">{esc(ui['vat'])}</p>
      <div class="map-wrap">
        <iframe title="{esc(ui['mapsBtn'])}" src="{embed}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>
      </div>
    </div>
  </div>
  <div class="wrap copy">{esc(ui['copy'])}</div>
</footer>
'''

FAB = lambda ui: f'''<a class="fab-wa" href="https://wa.me/{WA}" target="_blank" rel="noopener" aria-label="{esc(ui['wa'])}">
  <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path fill="currentColor" d="M20 11.5A8.5 8.5 0 1 1 11.5 3 8.5 8.5 0 0 1 20 11.5zm-8.5 7.4a7.3 7.3 0 0 0 3.7-1l2.6.8-.8-2.5a7.3 7.3 0 1 0-5.5 2.7zm4-5.2c-.2-.1-1.3-.6-1.5-.7s-.3-.1-.5.1-.6.7-.7.8-.3.2-.5.1a6 6 0 0 1-1.8-1.1 6.6 6.6 0 0 1-1.2-1.5c-.1-.2 0-.4.1-.5l.3-.4.1-.2a.4.4 0 0 0 0-.4l-.7-1.7c-.2-.4-.4-.3-.5-.3h-.4a.8.8 0 0 0-.6.3 2.5 2.5 0 0 0-.8 1.9 4.3 4.3 0 0 0 .9 2.3 9.8 9.8 0 0 0 3.8 3.3 12 12 0 0 0 1.3.5 3.1 3.1 0 0 0 1.4.1 2.4 2.4 0 0 0 1.6-1.1 2 2 0 0 0 .1-1.1c-.1-.1-.3-.2-.5-.3z"/></svg>
  <span>{esc(ui['wa'])}</span>
</a>
'''

def chrome_end(ui, depth, has_bar=False):
    p=prefix(depth)
    bar=""
    if has_bar:
        bar=f'''<nav class="bar" aria-label="{esc(ui['contact'])}">
  <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>
  <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a>
  <a class="bar-wa" href="https://wa.me/{WA}" target="_blank" rel="noopener">{esc(ui['wa'])}</a>
  <button type="button" id="openCart2">{esc(ui['cart'])} <span class="badge" id="cartCount2">0</span></button>
</nav>
<dialog id="cartDlg" class="dlg dlg-cart" aria-labelledby="cartTitle"></dialog>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
'''
    return footer(ui, depth)+FAB(ui)+bar+f'''<script src="{p}assets/pwa.js" defer></script>
<script src="{p}assets/catalog.js"></script>
<script src="{p}assets/app.js"></script>
</body>
</html>
'''

def schema_local():
    return json.dumps({
      "@context":"https://schema.org","@type":"LocalBusiness",
      "name":"رقم واحد | تأجير المعدات الصناعية",
      "legalName":LEGAL_NAME,
      "alternateName":["شركة رقم واحد لتأجير المعدات الصناعية","رقم واحد","Raqam Wahed Industrial Equipment Rental"],
      "description":"تأجير المعدات الصناعية في جميع مناطق المملكة العربية السعودية. المقر / الفرع في تبوك.",
      "telephone":["+966569146444","+966545444125"],
      "address":{"@type":"PostalAddress","streetAddress":"شارع الثلاثين","addressLocality":"الفيصلية الجنوبية، تبوك","postalCode":"47911","addressCountry":"SA"},
      "geo":{"@type":"GeoCoordinates","latitude":LAT,"longitude":LNG},
      "url":SITE+"/","hasMap":MAPS_URL,
      "vatID":VAT_NO,
      "identifier":{"@type":"PropertyValue","name":"Commercial Registration","propertyID":"CR","value":CR_NO},
      "aggregateRating":{"@type":"AggregateRating","ratingValue":RATING,"reviewCount":str(REVIEW_N),"bestRating":"5"},
      "areaServed":{"@type":"Country","name":"Saudi Arabia","alternateName":["المملكة العربية السعودية","جميع مناطق المملكة العربية السعودية"]}
    }, ensure_ascii=False)

# ---- pages content (AR/EN about, terms, privacy) ----
def about_body(ui):
    if ui["lang"]=="ar":
        return f'''
<main class="page"><div class="wrap prose">
<p class="crumb"><a href="index.html">{ui['crumbHome']}</a> / {ui['navAbout']}</p>
<h1>من نحن</h1>
<p><strong>شركة رقم واحد لتأجير المعدات الصناعية</strong> تقدّم معدات البناء والهدم والطاقة والسباكة والرصف للإيجار اليومي في <strong>جميع مناطق المملكة العربية السعودية</strong>.</p>
<p>مقرّنا وفرعنا حسب صفحة خرائط Google: <strong>{esc(ADDR_AR)}</strong> (رمز Plus Code: <span dir="ltr">{PLUS}</span>). يعرض هذا الموقع أكثر من 100 معدة في 11 قسماً متخصصاً. تختار المعدة ومدة الإيجار، ثم ترسل طلباً جاهزاً عبر واتساب على الرقم {PHONE_DISPLAY}، ونؤكّد معك التوفّر والسعر قبل التنفيذ.</p>
<p>نخدم جميع مناطق المملكة، والتوصيل خارج تبوك حسب الاتفاق. ويمكن طلب مشغّل للمعدة عند الحاجة. تفاصيل الخدمة في صفحة <a href="terms.html">الشروط والأحكام</a>.</p>
<div class="rating-box in-page"><a class="rating" href="{MAPS_URL}" target="_blank" rel="noopener"><strong>{RATING}</strong> ★ {ui['ratingLbl']} <small>({REVIEW_N} {ui['reviews']})</small></a>
<a class="btn btn-primary" href="{MAPS_URL}" target="_blank" rel="noopener">{ui['openMaps']}</a>
<a class="btn btn-dir" href="{MAPS_DIR}" target="_blank" rel="noopener">{ui['dirBtn']}</a></div>
<h2>بيانات النشاط</h2>
<ul class="facts">
<li><strong>الاسم التجاري:</strong> رقم واحد | تأجير المعدات الصناعية</li>
<li><strong>الاسم النظامي:</strong> {esc(LEGAL_NAME)}</li>
<li><strong>العنوان:</strong> {esc(ADDR_AR)}</li>
<li><strong>الحي:</strong> {DISTRICT_AR}</li>
<li><strong>ساعات العمل:</strong> {ui['hoursVal']} <a href="{MAPS_URL}" target="_blank" rel="noopener">{ui['mapsHoursLink']}</a></li>
<li><strong>السجل التجاري:</strong> <span dir="ltr">{CR_NO}</span></li>
<li><strong>الرقم الضريبي:</strong> <span dir="ltr">{VAT_NO}</span></li>
<li><strong>واتساب:</strong> <a href="https://wa.me/{WA}" target="_blank" rel="noopener" dir="ltr">{PHONE_DISPLAY}</a></li>
<li><strong>هاتف:</strong> <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> · <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a></li>
</ul>
<p>{esc(ui['vat'])}</p>
<p>لم نضف سنة تأسيس أو عنواناً غير عنوان فرع تبوك الظاهر على صفحة النشاط.</p>
<p><a class="btn btn-primary" href="index.html#catalog">{ui['browse']}</a></p>
</div></main>'''
    return f'''
<main class="page"><div class="wrap prose">
<p class="crumb"><a href="index.html">{ui['crumbHome']}</a> / {ui['navAbout']}</p>
<h1>About us</h1>
<p><strong>Raqam Wahed Industrial Equipment Rental</strong> (شركة رقم واحد لتأجير المعدات الصناعية — “Number One”) rents construction, demolition, power, plumbing and paving equipment by the day <strong>across all regions of Saudi Arabia</strong>.</p>
<p>Our headquarters / branch, as shown on the Google Maps listing, is <strong>{esc(ADDR_EN)}</strong> (Plus Code: <span dir="ltr">{PLUS}</span>). This site lists 100+ items in 11 categories. Choose an item and rental dates, then send a ready WhatsApp message to {PHONE_DISPLAY}; we confirm availability and price before we proceed.</p>
<p>We serve all regions of Saudi Arabia; delivery outside Tabuk is by agreement. You can also request an operator when needed. See the <a href="terms.html">terms</a> for how rental works.</p>
<div class="rating-box in-page"><a class="rating" href="{MAPS_URL}" target="_blank" rel="noopener"><strong>{RATING}</strong> ★ {ui['ratingLbl']} <small>({REVIEW_N} {ui['reviews']})</small></a>
<a class="btn btn-primary" href="{MAPS_URL}" target="_blank" rel="noopener">{ui['openMaps']}</a>
<a class="btn btn-dir" href="{MAPS_DIR}" target="_blank" rel="noopener">{ui['dirBtn']}</a></div>
<h2>Business details</h2>
<ul class="facts">
<li><strong>Trading name:</strong> Raqam Wahed | Industrial Equipment Rental (رقم واحد | تأجير المعدات الصناعية)</li>
<li><strong>Legal name:</strong> {esc(LEGAL_NAME)}</li>
<li><strong>Address:</strong> {esc(ADDR_EN)}</li>
<li><strong>District:</strong> {DISTRICT_EN}</li>
<li><strong>Hours:</strong> {ui['hoursVal']} <a href="{MAPS_URL}" target="_blank" rel="noopener">{ui['mapsHoursLink']}</a></li>
<li><strong>Commercial registration:</strong> <span dir="ltr">{CR_NO}</span></li>
<li><strong>VAT number:</strong> <span dir="ltr">{VAT_NO}</span></li>
<li><strong>WhatsApp:</strong> <a href="https://wa.me/{WA}" target="_blank" rel="noopener" dir="ltr">{PHONE_DISPLAY}</a></li>
<li><strong>Phone:</strong> <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> · <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a></li>
</ul>
<p>{esc(ui['vat'])}</p>
<p>We have not added a founding year, and we keep the Tabuk branch address shown on the Google listing (not a different registered address).</p>
<p><a class="btn btn-primary" href="index.html#catalog">{ui['browse']}</a></p>
</div></main>'''

def terms_body(ui):
    if ui["lang"]=="ar":
        return f'''
<main class="page"><div class="wrap prose">
<p class="crumb"><a href="index.html">{ui['crumbHome']}</a> / {ui['navTerms']}</p>
<h1>الشروط والأحكام</h1>
<p>هذه شروط عامة لتأجير المعدات الصناعية عبر موقع رقم واحد، الذي يخدم جميع مناطق المملكة العربية السعودية. مقرّ النشاط وفرعه في تبوك. أي بند يحتاج مبلغاً أو تفصيلاً خاصاً بالنشاط وُسم بـ <span class="tbd">يُحدد لاحقاً</span> ولم يُختلق له رقم. يتم تأكيد الشروط معك عند قبول الطلب عبر واتساب.</p>
<h2>1. طلب الإيجار وتأكيده</h2>
<p>يعرض الموقع أسعاراً يومية تقديرية. الطلب لا يُعد ملزماً للطرفين إلا بعد تأكيد التوفّر والسعر من خلال واتساب أو الاتصال. المعدات المصنّفة «معدة + عامل» سعرها حسب الطلب.</p>
<h2>2. مدة الإيجار</h2>
<p>تُحتسب المدة من تاريخ البداية إلى تاريخ النهاية، بما في ذلك اليوم الأول واليوم الأخير. الحد الأدنى يوم واحد ما لم يُتفق على غير ذلك كتابةً عبر واتساب.</p>
<h2>3. التوصيل ومناطق الخدمة</h2>
<p>نخدم جميع مناطق المملكة العربية السعودية. التوصيل داخل مدينة تبوك مقابل 100 ر.س للطلب (كما هو معلن في الموقع). التوصيل خارج تبوك حسب الاتفاق.</p>
<h2>4. مشغّل المعدة</h2>
<p>عند طلب مشغّل، تُضاف 50٪ من قيمة الإيجار، ما لم يُتفق على غير ذلك عند التأكيد.</p>
<h2>5. عربون أو تأمين</h2>
<p>قد يُطلب عربون أو مبلغ تأمين عند الاستلام أو قبل التسليم. قيمته وشروط استرداده <span class="tbd">يُحدد لاحقاً</span>.</p>
<h2>6. إثبات الهوية</h2>
<p>يُطلب إثبات هوية ساري عند استلام المعدة (مثل بطاقة الهوية أو الإقامة). الوثائق المطلوبة وأي ضمانات إضافية <span class="tbd">يُحدد لاحقاً</span>.</p>
<h2>7. المسؤولية عن المعدة والضرر</h2>
<p>المستأجر مسؤول عن استخدام المعدة الاستخدام المعتاد والآمن خلال فترة الإيجار، وعن إعادتها بحالة مشابهة لما استُلمت عليه، مع السماح بالاستهلاك الطبيعي. أي فقد أو ضرر يتجاوز الاستهلاك الطبيعي يتحمّله المستأجر، وتُحدَّد قيمة الإصلاح أو التعويض عند المعاينة. تفاصيل التغطية أو التأمين إن وُجدت <span class="tbd">يُحدد لاحقاً</span>.</p>
<h2>8. التأخير في الإعادة</h2>
<p>التأخير عن موعد الإعادة المتفق عليه قد يُحتسب يوماً إضافياً أو أكثر حسب مدة التأخير، أو مقابل تأخير. طريقة الاحتساب والمبلغ <span class="tbd">يُحدد لاحقاً</span>، ويُفضّل إشعارنا مسبقاً إذا احتجت تمديد المدة.</p>
<h2>9. الوقود والمواد الاستهلاكية</h2>
<p>مسؤولية تعبئة الوقود أو الزيوت أو المواد الاستهلاكية عند الاستلام والإعادة <span class="tbd">يُحدد لاحقاً</span>.</p>
<h2>10. الإلغاء والتعديل</h2>
<p>يمكنك طلب إلغاء أو تعديل الموعد عبر واتساب. سياسة الإلغاء وأي مقابل ينتج عنها <span class="tbd">يُحدد لاحقاً</span>.</p>
<h2>11. الضريبة والأسعار</h2>
<p>الأسعار غير شاملة ضريبة القيمة المضافة 15٪. يُضاف إلى تقدير الإيجار ضريبة القيمة المضافة بنسبة 15٪، ويظهر في حاسبة الموقع ورسالة واتساب الإجمالي قبل الضريبة، وقيمة الضريبة، والإجمالي شامل الضريبة. السعر النهائي هو ما يُتفق عليه عند تأكيد الطلب.</p>
<p>الرقم الضريبي: <span dir="ltr">{VAT_NO}</span>. الاسم النظامي: {esc(LEGAL_NAME)}. السجل التجاري: <span dir="ltr">{CR_NO}</span>.</p>
<h2>12. التواصل</h2>
<p>العنوان: {esc(ADDR_AR)}. للاستفسار: واتساب على <a href="https://wa.me/{WA}" target="_blank" rel="noopener" dir="ltr">{PHONE_DISPLAY}</a>، أو اتصال على <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> أو <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>. راجع أيضاً <a href="privacy.html">{ui['footerPrivacy']}</a>.</p>
</div></main>'''
    return f'''
<main class="page"><div class="wrap prose">
<p class="crumb"><a href="index.html">{ui['crumbHome']}</a> / {ui['navTerms']}</p>
<h1>Terms and conditions</h1>
<p>These are general terms for renting industrial equipment through the Raqam Wahed site, which serves all regions of Saudi Arabia. The business headquarters and branch are in Tabuk. Any item that needs a business-specific amount is marked <span class="tbd">to be determined later</span> — no figure has been invented. Terms are confirmed with you when the order is accepted on WhatsApp.</p>
<h2>1. Orders and confirmation</h2>
<p>Daily prices on the site are estimates. An order is not binding on either side until availability and price are confirmed on WhatsApp or by phone. Items listed as “equipment + operator” are priced on request.</p>
<h2>2. Rental period</h2>
<p>The period runs from the start date to the end date, including both the first and last day. The minimum is one day unless otherwise agreed in writing on WhatsApp.</p>
<h2>3. Delivery and service area</h2>
<p>We serve all regions of Saudi Arabia. Delivery to a site inside Tabuk is available for 100 SAR per order (as stated on the site). Delivery outside Tabuk is by agreement.</p>
<h2>4. Equipment operator</h2>
<p>If you request an operator, 50% of the rental is added, unless something else is agreed at confirmation.</p>
<h2>5. Deposit or security</h2>
<p>A deposit may be requested on pickup or before delivery. The amount and refund conditions are <span class="tbd">to be determined later</span>.</p>
<h2>6. Identification</h2>
<p>Valid ID may be required when you collect the equipment (for example a national ID or iqama). Required documents and any extra guarantees are <span class="tbd">to be determined later</span>.</p>
<h2>7. Care of the equipment and damage</h2>
<p>You are responsible for using the equipment in the usual, safe way during the rental, and for returning it in a similar condition, allowing for normal wear. Loss or damage beyond normal wear is your responsibility; the cost of repair or replacement is set after inspection. Any insurance cover, if it exists, is <span class="tbd">to be determined later</span>.</p>
<h2>8. Late return</h2>
<p>Returning the equipment after the agreed time may be charged as extra day(s) or a late fee. How that is calculated is <span class="tbd">to be determined later</span>. Please tell us in advance if you need to extend.</p>
<h2>9. Fuel and consumables</h2>
<p>Who fills fuel, oil or consumables at pickup and return is <span class="tbd">to be determined later</span>.</p>
<h2>10. Cancellation and changes</h2>
<p>You can ask to cancel or change a booking on WhatsApp. The cancellation policy and any fee are <span class="tbd">to be determined later</span>.</p>
<h2>11. Tax and prices</h2>
<p>Prices exclude 15% VAT. The site calculator and the WhatsApp order message show the subtotal excluding VAT, the 15% VAT amount, and the total including VAT. The final price is what we agree when the order is confirmed.</p>
<p>VAT number: <span dir="ltr">{VAT_NO}</span>. Legal name: {esc(LEGAL_NAME)}. Commercial registration: <span dir="ltr">{CR_NO}</span>.</p>
<h2>12. Contact</h2>
<p>Address: {esc(ADDR_EN)}. For questions: WhatsApp at <a href="https://wa.me/{WA}" target="_blank" rel="noopener" dir="ltr">{PHONE_DISPLAY}</a>, or call <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> or <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>. See also the <a href="privacy.html">privacy policy</a>.</p>
</div></main>'''

def privacy_body(ui):
    if ui["lang"]=="ar":
        return f'''
<main class="page"><div class="wrap prose">
<p class="crumb"><a href="index.html">{ui['crumbHome']}</a> / {ui['footerPrivacy']}</p>
<h1>سياسة الخصوصية</h1>
<p>هذه السياسة توضّح كيف يتعامل موقع رقم واحد لتأجير المعدات مع البيانات. الموقع ثابت، بلا حسابات وبلا خادم يخزّن الطلبات.</p>
<h2>ما لا نخزّنه على الموقع</h2>
<p>لا توجد لوحة تحكّم للطلبات، ولا قاعدة بيانات للعملاء على هذا الموقع. لا نطلب إنشاء حساب، ولا نحتفظ بأسماء أو أرقام أو عناوين على خادمنا لأن الموقع لا يرسل نماذج إلى خادم خاص بنا.</p>
<h2>ماذا يحدث عند الطلب</h2>
<p>عند الضغط على «اطلب عبر واتساب» أو «اسأل عن السعر»، يفتح تطبيق أو موقع واتساب وبه رسالة جاهزة تتضمّن المعدة والتواريخ والتكلفة التقديرية، وما كتبته من اسم وموقع إن أدخلتهما. تُرسل الرسالة عبر واتساب إلى الرقم {PHONE_DISPLAY}، وتخضع بعدها لسياسة خصوصية واتساب (شركة Meta) وليس لتخزين على موقعنا.</p>
<h2>ما يبقى على جهازك فقط</h2>
<ul>
<li><strong>سلة التأجير:</strong> تُحفظ مؤقتاً في جلسة المتصفح (sessionStorage) حتى تغلق التبويب، ولا تُرفع إلى خادم.</li>
<li><strong>تفضيل إخفاء تنبيه التثبيت:</strong> إن ضغطت «لاحقاً» على تنبيه «ثبّت التطبيق»، يُحفظ اختيارك محلياً في جهازك حتى لا يظهر التنبيه في كل زيارة.</li>
</ul>
<p>يمكنك مسح بيانات الموقع من إعدادات المتصفح في أي وقت.</p>
<h2>ملفات الارتباط والتتبّع</h2>
<p>هذا الموقع لا يضع ملفات تعريف ارتباط للتسويق أو التحليل، ولا يتضمّن شبكات إعلان من طرف ثالث. إن فتحت خريطة جوجل المضمّنة أو رابط خرائط Google أو واتساب، فقد تجمع تلك الخدمات بياناتها وفق سياساتها.</p>
<h2>التواصل معنا بشأن بياناتك</h2>
<p>إذا راسلتنا عبر واتساب أو الهاتف، تصلنا الرسالة في ذلك التطبيق. لطلب حذف محادثة أو عدم التواصل لاحقاً، راسلنا على واتساب <a href="https://wa.me/{WA}" target="_blank" rel="noopener" dir="ltr">{PHONE_DISPLAY}</a> أو اتصل على <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> أو <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>.</p>
<h2>تحديث السياسة</h2>
<p>إذا تغيّرت طريقة عمل الموقع لاحقاً (مثلاً بإضافة نموذج أو خدمة تحليلات)، سنحدّث هذه الصفحة قبل جمع أي بيانات جديدة.</p>
</div></main>'''
    return f'''
<main class="page"><div class="wrap prose">
<p class="crumb"><a href="index.html">{ui['crumbHome']}</a> / {ui['footerPrivacy']}</p>
<h1>Privacy policy</h1>
<p>This policy explains how the Raqam Wahed Equipment Rental site handles data. The site is static, with no accounts and no server that stores orders.</p>
<h2>What we do not store on the site</h2>
<p>There is no orders dashboard and no customer database on this site. We do not ask you to create an account, and we do not keep names, numbers or addresses on our server, because the site does not submit forms to a server of ours.</p>
<h2>What happens when you order</h2>
<p>When you tap “Order via WhatsApp” or “Ask for a price”, WhatsApp opens with a ready message that includes the item, dates, estimated total, and any name or location you typed. The message is sent via WhatsApp to {PHONE_DISPLAY} and is then subject to WhatsApp’s privacy policy (Meta), not stored on this site.</p>
<h2>What stays on your device only</h2>
<ul>
<li><strong>Rental cart:</strong> kept temporarily in the browser session (sessionStorage) until you close the tab, and is not uploaded to a server.</li>
<li><strong>Install-hint preference:</strong> if you dismiss the “Install app” hint, that choice is stored locally on your device so the hint does not appear every visit.</li>
</ul>
<p>You can clear the site’s data at any time from your browser settings.</p>
<h2>Cookies and tracking</h2>
<p>This site does not set marketing or analytics cookies, and it does not include third-party ad networks. If you open the embedded Google Map, a Google Maps link, or WhatsApp, those services may collect data under their own policies.</p>
<h2>Contacting us about your data</h2>
<p>If you message us on WhatsApp or by phone, the message arrives in that app. To ask us to delete a conversation or not contact you again, WhatsApp <a href="https://wa.me/{WA}" target="_blank" rel="noopener" dir="ltr">{PHONE_DISPLAY}</a> or call <a href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a> or <a href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>.</p>
<h2>Updates</h2>
<p>If the site later changes (for example by adding a form or analytics), we will update this page before collecting any new data.</p>
</div></main>'''

def write(path, text):
    path=Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print("wrote", path.relative_to(ROOT), "bytes", len(text))

def home_page(lang):
    ui=UI[lang]; depth=0 if lang=="ar" else 1
    canonical=alt_url(lang,"home")
    extra=hreflang(lang,"home")+f'\n<script type="application/ld+json">\n{schema_local()}\n</script>\n' if lang=="ar" else hreflang(lang,"home")+ "\n"
    # fix extra - hreflang() already in head() if we pass it as extra and not duplicate. We'll pass hreflang as extra and skip inside head by replacing.
    body_class = ' class="has-bar"'
    root_attr = './' if lang=="ar" else '../'
    asset_attr = 'assets/' if lang=="ar" else '../assets/'
    h = head(ui, ui["homeTitle"], ui["homeDesc"], canonical, depth, og_title=ui["ogTitle"], extra=hreflang(lang,"home")+(f'<script type="application/ld+json">{schema_local()}</script>\n' if lang=="ar" else ""))
    # head() currently injects empty hreflang via `if False`. Good, extra has the real tags.
    h=h.replace('<body>', '')  # head has no body
    page=h+f'''<body class="has-bar" data-root="{root_attr}" data-asset="{asset_attr}" data-page="catalog">
<a class="skip" href="#catalog">{esc(ui['skip'])}</a>
'''+header(ui, depth, "home", has_cart=True)+f'''
<section class="hero">
  <div class="wrap">
    <p class="eyebrow">{esc(ui['heroEyebrow'])}</p>
    <h1>{esc(ui['heroH1'])}</h1>
    <p class="lead">{esc(ui['heroLead'])}</p>
    <div class="hero-cta">
      <a class="btn btn-lg btn-primary" href="#catalog">{esc(ui['browse'])}</a>
      <a class="btn btn-lg btn-wa" href="https://wa.me/{WA}" target="_blank" rel="noopener">{esc(ui['waUs'])}</a>
      <a class="btn btn-lg btn-ghost-d hide-sm" href="tel:+{WA}" dir="ltr">{PHONE_DISPLAY}</a>
      <a class="btn btn-lg btn-ghost-d hide-sm" href="tel:+{PHONE2}" dir="ltr">{PHONE2_DISPLAY}</a>
    </div>
    <ul class="stats" aria-label="summary">
      <li><b id="statItems">—</b><span>{esc(ui['statItems'])}</span></li>
      <li><b id="statCats">—</b><span>{esc(ui['statCats'])}</span></li>
      <li><b>{esc(ui['regionStat'])}</b><span>{esc(ui['regionStatLabel'])}</span></li>
      <li><b>50%</b><span>{esc(ui['opStat'])}</span></li>
    </ul>
  </div>
</section>
<main>
<section id="catalog" class="wrap catalog" aria-labelledby="h-cat">
  <h2 id="h-cat" class="sr">{esc(ui['navEquip'])}</h2>
  <div class="tools">
    <label class="search"><span class="sr">{esc(ui['searchSr'])}</span>
      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path d="m20 20-3.5-3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
      <input id="q" type="search" placeholder="{esc(ui['searchPh'])}" autocomplete="off" enterkeyhint="search">
    </label>
    <label class="sort"><span class="sr">{esc(ui['sortSr'])}</span>
      <select id="sort"><option value="def">{esc(ui['sortDef'])}</option><option value="asc">{esc(ui['sortAsc'])}</option><option value="desc">{esc(ui['sortDesc'])}</option></select>
    </label>
  </div>
  <div class="chips-wrap">
    <button class="arrow arrow-r" id="chipPrev" type="button" aria-label="{esc(ui['catPrev'])}">›</button>
    <div class="chips" id="chips" role="tablist" aria-label="{esc(ui['navEquip'])}"></div>
    <button class="arrow arrow-l" id="chipNext" type="button" aria-label="{esc(ui['catNext'])}">‹</button>
  </div>
  <p class="count" id="count" role="status" aria-live="polite"></p>
  <div class="grid" id="grid"></div>
  <div class="empty" id="empty" hidden>
    <p>{esc(ui['empty'])}</p>
    <a class="btn btn-wa" id="emptyWa" target="_blank" rel="noopener">{esc(ui['emptyWa'])}</a>
  </div>
</section>
<section id="terms" class="terms">
  <div class="wrap">
    <h2>{esc(ui['how'])}</h2>
    <ol class="steps">
      <li><b>1</b><span>{esc(ui['step1'])}</span></li>
      <li><b>2</b><span>{esc(ui['step2'])}</span></li>
      <li><b>3</b><span>{esc(ui['step3'])}</span></li>
    </ol>
    <p class="note">{esc(ui['notePrices'])}</p>
    <p class="note vat-note">{esc(ui['vat'])}</p>
  </div>
</section>
</main>
'''+chrome_end(ui, depth, has_bar=True)
    dest = ROOT/"index.html" if lang=="ar" else ROOT/"en/index.html"
    write(dest, page)

def static_page(lang, kind, title_key, desc_key, body_fn):
    ui=UI[lang]; depth=0 if lang=="ar" else 1
    canonical=alt_url(lang, kind)
    h=head(ui, ui[title_key], ui[desc_key], canonical, depth, extra=hreflang(lang, kind))
    root = './' if depth==0 else '../'
    asset = 'assets/' if depth==0 else '../assets/'
    page=h+f'<body data-root="{root}" data-asset="{asset}" data-page="{kind}">\n'+header(ui, depth, kind, has_cart=False)+body_fn(ui)+chrome_end(ui, depth, has_bar=False)
    dest = (ROOT/f"{kind}.html") if lang=="ar" else (ROOT/"en"/f"{kind}.html")
    write(dest, page)

OG_MARK = "ksa-industrial-v1"

def og_key(it):
    """Hash of everything the OG card shows, so unchanged items are not re-rendered."""
    h = hashlib.sha256()
    h.update(OG_MARK.encode())
    h.update(json.dumps([it["name"], it["nameEn"], it["price"], it.get("img")], ensure_ascii=False).encode())
    if it.get("img"):
        h.update((ROOT/"assets"/"img"/it["img"]).read_bytes())
    return h.hexdigest()[:16]

def item_og(it):
    out = ROOT/"assets"/"og"/f"{it['slug']}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    key = og_key(it)
    if out.exists() and OG_CACHE.get(it["slug"]) == key:
        return f"{SITE}/assets/og/{it['slug']}.jpg"
    OG_CACHE[it["slug"]] = key
    W,H=1200,630
    im=Image.new("RGB",(W,H),(15,23,42))
    d=ImageDraw.Draw(im)
    # stripe
    for i in range(-H,W,36):
        d.polygon([(i,0),(i+18,0),(i+18+H,H),(i+H,H)], fill=(22,32,52))
    d.rectangle((0,H-18,W,H), fill=(249,115,22))
    # photo
    if it.get("img"):
        try:
            ph=Image.open(ROOT/"assets"/"img"/it["img"]).convert("RGB")
            box=(36,36,560,H-36)
            bw,bh=box[2]-box[0],box[3]-box[1]
            ph.thumbnail((bw,bh))
            x=box[0]+(bw-ph.size[0])//2
            y=box[1]+(bh-ph.size[1])//2
            # white card
            d.rounded_rectangle((box[0]-8,box[1]-8,box[2]+8,box[3]+8), radius=20, fill=(255,255,255))
            im.paste(ph,(x,y))
        except Exception:
            pass
    font_path=str(ROOT/"tools"/"fonts"/"NotoKufiArabic-VariableFont_wght.ttf")
    cairo=str(ROOT/"tools"/"fonts"/"Cairo-VariableFont_slnt,wght.ttf")
    try:
        f_brand=ImageFont.truetype(font_path, 36)
        f_name=ImageFont.truetype(font_path, 44)
        f_en=ImageFont.truetype(cairo, 28)
        f_price=ImageFont.truetype(cairo, 40)
    except Exception:
        f_brand=f_name=f_en=f_price=ImageFont.load_default()
    tx=620
    d.text((tx,80), "رقم واحد | تأجير المعدات الصناعية", font=f_brand, fill=(253,186,116))
    # wrap Arabic name
    name=it["name"]
    d.text((tx,150), name, font=f_name, fill=(255,255,255))
    d.text((tx,260), it["nameEn"], font=f_en, fill=(203,213,225))
    if it["price"] is not None:
        d.text((tx,360), f"{it['price']} SAR / day", font=f_price, fill=(249,115,22))
    else:
        d.text((tx,360), "Price on request", font=f_price, fill=(249,115,22))
    d.text((tx,480), "Saudi Arabia  •  0569146444", font=f_en, fill=(203,213,225))
    im.save(out, "JPEG", quality=82, optimize=True)
    return f"{SITE}/assets/og/{it['slug']}.jpg"


def item_page(it, lang):
    ui=UI[lang]; depth=1 if lang=="ar" else 2
    name=it["name"] if lang=="ar" else it["nameEn"]
    desc=it["desc"] if lang=="ar" else it["descEn"]
    cat=it["cat"] if lang=="ar" else it["catEn"]
    canonical=alt_url(lang,"item",it["slug"])
    og=f"{SITE}/assets/og/{it['slug']}.jpg"
    title=f"{name} | {ui['brandFull']}"
    if it["price"] is not None:
        pr = f"{it['price']} ر.س/يوم" if lang=="ar" else f"{it['price']} SAR/day"
    else:
        pr = ui["onReq"]
    meta_desc=f"{desc} — {pr} — {('للإيجار في السعودية' if lang=='ar' else 'for rent in Saudi Arabia')}"
    pfx=prefix(depth)
    root = "../" if depth==1 else "../../"
    asset = f"{pfx}assets/"
    priced = it["price"] is not None
    price_html = (f'<div class="price"><b>{it["price"]}</b><span>{esc(ui["perDay"])}</span></div><p class="vat-note">{esc(ui["vat"])}</p>' if priced else f'<div class="price req"><b>{esc(ui["onReq"])}</b></div>')
    if it.get("img"):
        stem=it["img"].rsplit(".",1)[0]
        img = f'<picture><source type="image/webp" srcset="{pfx}assets/img/{stem}.webp"><img src="{pfx}assets/img/{stem}.jpg" alt="{esc(name)}" width="640" height="480"></picture>'
    else:
        img = '<div class="ph" aria-hidden="true"></div>'
    home = "../index.html"  # parent of item/ or en/item/
    cat_home = f"{home}#catalog"
    related=[x for x in ITEMS if x["cat"]==it["cat"] and x["id"]!=it["id"]][:4]
    rel=""
    if related:
        cards=""
        for r in related:
            rn=r["name"] if lang=="ar" else r["nameEn"]
            if r.get("img"):
                rst=r["img"].rsplit(".",1)[0]
                im=f'<picture><source type="image/webp" srcset="{pfx}assets/img/{rst}.webp"><img src="{pfx}assets/img/{rst}.jpg" alt="" loading="lazy"></picture>'
            else:
                im=""
            cards+=f'<a class="rel-card" href="{r["slug"]}.html">{im}<span>{esc(rn)}</span></a>'
        rel=f'<section class="related wrap"><h2>{esc(ui["related"])}</h2><div class="rel-grid">{cards}</div></section>'
    offer=""
    if priced:
        offer=json.dumps({"@context":"https://schema.org","@type":"Product","name":name,"description":desc,
            "image": og if it.get("img") else f"{SITE}/og.png",
            "brand":{"@type":"Brand","name":"رقم واحد لتأجير المعدات الصناعية"},
            "offers":{"@type":"Offer","priceCurrency":"SAR","price":str(it["price"]),"valueAddedTaxIncluded":False,"url":canonical}}, ensure_ascii=False)
    extra=hreflang(lang,"item",it["slug"])+(f'<script type="application/ld+json">{offer}</script>\n' if offer else "")
    h=head(ui, title, meta_desc, canonical, depth, og_image=og, og_title=name, extra=extra)
    page=h+f'''<body class="has-bar" data-root="{root}" data-asset="{asset}" data-page="item" data-slug="{esc(it['slug'])}">
'''+header(ui, depth, "item", has_cart=True, slug=it["slug"])+f'''
<main class="item-page">
  <div class="wrap">
    <p class="crumb"><a href="{home}">{esc(ui['crumbHome'])}</a> / <a href="{cat_home}">{esc(ui['navEquip'])}</a> / {esc(name)}</p>
    <div class="item-layout">
      <div class="item-photo">{img}</div>
      <div class="item-info">
        <span class="tag">{esc(cat)}</span>
        <h1>{esc(name)}</h1>
        <p class="item-desc">{esc(desc)}</p>
        {price_html}
        <div class="share-row">
          <button type="button" class="btn btn-ghost" id="shareBtn">{esc(ui['share'])}</button>
          <a class="btn btn-ghost" href="{cat_home}">{esc(ui['back'])}</a>
        </div>
        <div id="orderBox" class="order-box"></div>
      </div>
    </div>
  </div>
  {rel}
</main>
'''+chrome_end(ui, depth, has_bar=True)
    dest = (ROOT/"item"/f"{it['slug']}.html") if lang=="ar" else (ROOT/"en"/"item"/f"{it['slug']}.html")
    write(dest, page)

def credits_rows_data():
    """Credit rows follow the live catalog. A photo with no entry in credits.json is the
    owner's own upload and is not listed. Items without a photo get a 'no match' row."""
    cred = json.loads((ROOT/"assets"/"credits.json").read_text())
    by_file = {}
    for e in cred["items"]:
        if e.get("file") and not e.get("missing"):
            by_file.setdefault(e["file"], []).append(e)
    rows, with_photo, files = [], 0, set()
    for it in ITEMS:
        if not it.get("img"):
            rows.append({"name": it["name"], "nameEn": it["nameEn"], "missing": True})
            continue
        with_photo += 1; files.add(it["img"])
        cands = by_file.get(it["img"])
        if not cands:
            continue
        own = next((c for c in cands if c["slug"] == it["slug"]), None)
        e = own or cands[0]
        rows.append(dict(e, name=it["name"], nameEn=it["nameEn"], shared_from=e.get("shared_from") if own else (e["slug"] or True)))
    stats = {"items": len(ITEMS), "with_photo": with_photo, "distinct_photos": len(files)}
    return rows, stats

def credits_body(ui):
    rows_data, st = credits_rows_data()
    rows = []
    for e in rows_data:
        name = e["name"] if ui["lang"]=="ar" else e["nameEn"]
        if e.get("missing"):
            note = "لا تتوفر صورة مرخّصة تجارياً مطابقة" if ui["lang"]=="ar" else "No matching commercially licensed photo found"
            rows.append(f"<tr><td>{esc(name)}</td><td colspan='3'>{esc(note)}</td></tr>")
            continue
        lic = e.get("license") or ""
        lic_url = e.get("license_url") or ""
        lic_html = f'<a href="{esc(lic_url)}" target="_blank" rel="noopener">{esc(lic)}</a>' if lic_url else esc(lic)
        author = e.get("creator") or "unknown"
        page = e.get("page") or ""
        src = f'<a href="{esc(page)}" target="_blank" rel="noopener">{esc(page)}</a>' if page else ""
        share = ""
        if e.get("shared_from"):
            share = " (صورة مشتركة)" if ui["lang"]=="ar" else " (shared photo)"
        rows.append(f"<tr><td>{esc(name)}{share}</td><td>{esc(author)}</td><td>{lic_html}</td><td>{src}</td></tr>")
    body = "\n".join(rows)
    if ui["lang"]=="ar":
        intro = (
            f"<p class=\"crumb\"><a href=\"index.html\">{ui['crumbHome']}</a> / مصادر الصور</p>"
            f"<h1>مصادر الصور ورخصها</h1>"
            f"<p>صور المعدات في هذا الموقع من مصادر تسمح بالاستخدام التجاري (ويكيميديا كومنز أو مكتبات مماثلة عبر Openverse): الملكية العامة، CC0، CC BY، أو CC BY-SA. نذكر المؤلف والرخصة ورابط المصدر كما هو مطلوب.</p>"
            f"<p>عدد المعدات ذات الصورة: {st.get('with_photo',0)} من {st.get('items',102)}، من {st.get('distinct_photos',0)} صورة أصلية. بعض المعدات المتشابهة (مثل أحجام مختلفة أو خدمة مع عامل) تشترك في الصورة نفسها. المعدات بلا صورة مطابقة لم نضع لها صورة خاطئة.</p>"
            f"<table class=\"credits\"><thead><tr><th>المعدة</th><th>المؤلف</th><th>الرخصة</th><th>المصدر</th></tr></thead><tbody>\n{body}\n</tbody></table>"
        )
    else:
        intro = (
            f"<p class=\"crumb\"><a href=\"index.html\">{ui['crumbHome']}</a> / Image credits</p>"
            f"<h1>Image credits and licenses</h1>"
            f"<p>Equipment photos on this site come from sources that allow commercial use (Wikimedia Commons or similar libraries via Openverse): Public Domain, CC0, CC BY, or CC BY-SA. Author, license and source link are listed as required.</p>"
            f"<p>Items with a photo: {st.get('with_photo',0)} of {st.get('items',102)}, from {st.get('distinct_photos',0)} original images. Some similar items (size variants or a service with an operator) share a photo. Items without a good match were left without a picture rather than using the wrong equipment.</p>"
            f"<table class=\"credits\"><thead><tr><th>Item</th><th>Author</th><th>License</th><th>Source</th></tr></thead><tbody>\n{body}\n</tbody></table>"
        )
    return f"<main class=\"page\"><div class=\"wrap prose\">{intro}</div></main>"


def sitemap():
    urls=[f"{SITE}/", f"{SITE}/about.html", f"{SITE}/terms.html", f"{SITE}/privacy.html", f"{SITE}/credits.html",
          f"{SITE}/en/", f"{SITE}/en/about.html", f"{SITE}/en/terms.html", f"{SITE}/en/privacy.html", f"{SITE}/en/credits.html"]
    for it in ITEMS:
        urls.append(f"{SITE}/item/{it['slug']}.html")
        urls.append(f"{SITE}/en/item/{it['slug']}.html")
    body="\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    write(ROOT/"sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+body+"\n</urlset>\n")
    print("sitemap urls", len(urls))

def main():
    print("OG images...")
    for it in ITEMS:
        item_og(it)
    OG_CACHE_FILE.write_text(json.dumps({k:OG_CACHE[k] for k in sorted(OG_CACHE) if k in {i["slug"] for i in ITEMS}}, indent=0)+"\n")
    print("pages...")
    home_page("ar"); home_page("en")
    for kind, tk, dk, fn in [
        ("about","aboutTitle","aboutDesc", about_body),
        ("terms","termsTitle","termsDesc", terms_body),
        ("privacy","privacyTitle","privacyDesc", privacy_body),
        ("credits","creditsTitle","creditsDesc", credits_body),
    ]:
        static_page("ar", kind, tk, dk, fn)
        static_page("en", kind, tk, dk, fn)
    # clean old item dirs
    for d in (ROOT/"item", ROOT/"en"/"item"):
        if d.exists(): shutil.rmtree(d)
        d.mkdir(parents=True)
    for it in ITEMS:
        item_page(it, "ar")
        item_page(it, "en")
    sitemap()
    print("done")

if __name__=="__main__":
    main()
