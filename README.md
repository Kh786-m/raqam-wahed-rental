# رقم واحد | تأجير المعدات الصناعية — موقع ثابت (المملكة العربية السعودية)

موقع عربي RTL ثابت (HTML/CSS/JS فقط، بدون خادم وبدون تخزين بيانات عملاء). الطلب يُرسل عبر رسالة واتساب جاهزة إلى 0569146444. للاتصال أيضاً: 0545444125.

النسخة الإنجليزية: [`/en/`](https://kh786-m.github.io/raqam-wahed-rental/en/).

الموقع المنشور: https://kh786-m.github.io/raqam-wahed-rental/

## مصدر البيانات ولوحة الإدارة
- **مصدر الحقيقة الوحيد:** `data/items.json` (الأقسام + المعدات: الاسم عربي/إنجليزي، السعر، القسم، الصورة، الوصف، `hidden`).
- عند كل push على `main` يشغّل `.github/workflows/deploy.yml` الأمر `tools/build_data.py` (يولّد `assets/catalog.js`، ويتأكد من وجود webp+jpg لكل صورة، ويحذف الصور وبيانات المصادر غير المستخدمة) ثم `tools/build_site.py` (صفحات عربي/إنجليزي، صفحات المعدات، صور OG، مصادر الصور، sitemap)، ثم يحفظ الملفات المولّدة في `main` وينشر على GitHub Pages.
- محليًا: `python3 tools/build_data.py && python3 tools/build_site.py`. (`tools/build_catalog.py` و`raw_items.json` للاستيراد الأول فقط، ولا يُستخدمان بعد الآن.)
- **لوحة الإدارة:** `/admin.html` (غير مرتبطة من الموقع، `noindex`). الدخول برمز من 6 أرقام يفك تشفير مفتاح GitHub (fine-grained، مستودع واحد فقط) المخزّن مشفّرًا في `assets/admin-seal.json` (PBKDF2-SHA256 بمليون تكرار ثم AES-256-GCM). التعديلات تُحفظ كـ commit على `main` عبر GitHub API ثم يعيد الـ workflow بناء الموقع.
- تفعيل/تغيير الرمز أو المفتاح: `RENTAL_ADMIN_PIN=123456 RENTAL_ADMIN_GH_TOKEN=github_pat_... node tools/seal-admin.mjs --verify` ثم commit لملف `assets/admin-seal.json`.
- اختبار اللوحة بدون GitHub حقيقي: `python tools/test_admin.py [مجلد_صور]` (يستخدم رمزًا ومفتاحًا وهميين و GitHub API مُحاكى).
- الصور التي ترفعها من اللوحة هي صورك الخاصة فلا يظهر لها سطر في صفحة المصادر. الصور المرخّصة المحذوفة يُحذف سطرها تلقائيًا.

## الصفحات والتطبيق
- صفحة لكل معدة: `item/<slug>.html` و`en/item/<slug>.html` (رابط قابل للمشاركة، حاسبة، طلب واتساب، زر مشاركة).
- `about.html` من نحن، `terms.html` الشروط والأحكام، `privacy.html` سياسة الخصوصية (ونسخها تحت `en/`).
- يمكن تثبيت الموقع كتطبيق (PWA): `manifest.webmanifest` و`sw.js`.
- مصادر الصور والرخص: `credits.html` و`en/credits.html`.
- الموقع يقدّم تأجير المعدات الصناعية في جميع مناطق المملكة العربية السعودية. المقر / الفرع في تبوك. العنوان وإحداثيات الخريطة وتقييم جوجل مأخوذة من صفحة النشاط على خرائط Google. ساعات العمل تُفتح من الرابط إلى الخرائط. الاسم النظامي: شركة رقم واحد للمقاولات، السجل التجاري 1009099827، الرقم الضريبي 312528871700003. الأسعار غير شاملة ضريبة القيمة المضافة 15٪ (الحاسبة ورسالة واتساب تظهر الإجمالي قبل الضريبة والضريبة والإجمالي شامل الضريبة).
- رقم واتساب الموقع يبقى 0569146444. رقم اتصال إضافي: 0545444125 (tel:+966545444125) — ليس بديلاً للواتساب.

## ملاحظات
- الصور مأخوذة من الموقع القديم (مصادر خارجية) — يُفضّل استبدالها بصور المعدات الخاصة.

## Business pages (quote, offers, our work, reviews)
- `/quote.html` (+ `/en/quote.html`): business quote request; builds a structured WhatsApp message (no backend). "Add to quote" buttons on cards/items save a list in the visitor's own `localStorage` (`rw_quote`).
- `/offers.html`, `/projects.html` (+ `/en/`): driven by `data/offers.json` and `data/projects.json` (both ship empty with a friendly empty state). Offers expire by date in the browser. See `data/README.md` for the schemas.
- Google rating badge on home (4.4 / 45, from `data/reviews.json`); review quotes appear only if real, verbatim ones are added there.
- `data/site.json`: `googleSiteVerification`, `customDomain`, `email` (all empty). Arabic step list for Search Console + domain: `docs/`.
- Tests: `tools/test_new.py BASE_URL [shots_dir]` (shipped state) and `tools/test_new.py --fixtures [port] [shots_dir]` (temp build with sample offers/projects/reviews/site data).
