# ملفات البيانات / Data files

كل ملف هنا يُحوَّل تلقائياً إلى صفحات الموقع عند كل رفع إلى main (GitHub Actions). إذا كان الملف خاطئاً يفشل البناء برسالة واضحة ولا يُنشر شيء.

## items.json — المعدات (تعدّلها لوحة /admin.html)

## offers.json — العروض والخصومات
```json
{"offers":[{
  "id": "ramadan-1",
  "title": {"ar": "عرض رمضان", "en": "Ramadan offer"},
  "description": {"ar": "…", "en": "…"},
  "items": ["slug-1", "slug-2"],
  "discountPercent": 10,
  "price": null,
  "start": "2026-12-10",
  "end": "2026-12-31",
  "active": true
}]}
```
- ضع `discountPercent` (1–90) **أو** `price` (سعر اليوم للعرض) — واحد فقط.
- `end` إلزامي (تاريخ بصيغة YYYY-MM-DD)؛ بعده يختفي العرض تلقائياً من الصفحة ومن شارات الكتالوج دون إعادة بناء.
- `items` هي slugs معدات موجودة في items.json. `active:false` يوقف العرض.
- لا يغيّر العرض حاسبة الأسعار؛ السعر النهائي يُؤكَّد على واتساب.

## projects.json — أعمالنا
```json
{"projects":[{
  "id": "tabuk-site-1",
  "title": {"ar": "تجهيز موقع …", "en": "…"},
  "city": {"ar": "تبوك", "en": "Tabuk"},
  "date": "2026-11",
  "photos": ["assets/projects/tabuk-site-1-a.jpg"],
  "items": ["slug-1"],
  "description": {"ar": "…", "en": "…"}
}]}
```
- الصور ملفات حقيقية من مشاريعك داخل `assets/projects/` (jpg/webp/png، يفضّل عرض 1200px فما دون). الملف الناقص يُفشل البناء.

## reviews.json — تقييمات Google
- `rating` و`count` هما رقما صفحة النشاط على الخرائط (4.4 / 45) وتظهر في الشارة وJSON-LD.
- `reviews` فارغة. لإظهار آراء العملاء الحقيقية انسخها **حرفياً** من صفحتك على Google (حتى 5):
  `{"name":"الاسم الأول","stars":5,"text":"النص كما كُتب","date":"2026-10-01","lang":"ar"}`

## site.json — إعدادات الموقع
- `googleSiteVerification`: قيمة content فقط من علامة Search Console (فارغة الآن).
- `customDomain`: مثل `www.example.sa` بعد شراء الدومين (فارغة الآن) — يغيّر الروابط الأساسية وsitemap وrobots.
- `email`: إن وُجد بريد رسمي يظهر زر «أرسل بالبريد» في نموذج عرض السعر (فارغ الآن).
