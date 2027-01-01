# Graphics, colour and the future website

## فارسی

### شکل‌ها و وکتور

با گزینهٔ `--vectorize-figures` شکل‌های سند استخراج و موجودی می‌شوند،
نسخهٔ SVG آن‌ها با ردیاب داخلی پروژه ساخته می‌شود و نسخهٔ وکتوری در همان
پاراگراف شکل اصلی، کنار تصویر اصلی، داخل DOCX درج می‌شود
(`asvg:svgBlip`). تصویر اصلی هرگز حذف نمی‌شود؛ اگر خواننده‌ای SVG داخل
Word را پشتیبانی نکند، شکل اصلی و فایل‌های پوشهٔ شکل‌ها باقی می‌مانند.

### رنگ و تم

رنگ و سبک runهای موجود هنگام اعمال ترجمه حفظ می‌شود. با `--theme`
می‌توان تم رنگی آماده انتخاب کرد: `ocean`، `sunset`، `forest` و
`royal`. عنوان‌ها و معادله‌ها رنگ تم می‌گیرند و پاراگراف‌های «نکته:»
برجسته می‌شوند؛ متن اصلی پرکنتراست می‌ماند تا خوانایی خراب نشود.

### جلد کتاب

با `--cover-title` و `--cover-author` و `--cover-subject` صفحهٔ جلد
فارسی به ابتدای سند اضافه و جلد SVG جداگانه هم کنار خروجی ساخته می‌شود.

### مسیر وب‌سایت و هاست آینده

الان هیچ هاستی خریده و چیزی منتشر نشده است. معماری برای آن روز آماده
است: هستهٔ پایتون (`src/stqa/`) از رابط‌ها جدا است؛ CLI و رابط وب محلی
فقط روی هسته سوارند. برای استقرار آینده:

1. هسته به‌صورت کتابخانه و CLI روی سرور نصب می‌شود و رابط وب پشت
   reverse proxy با HTTPS قرار می‌گیرد.
2. سند کاربر فقط در فضای موقت همان کار پردازش و بعد حذف می‌شود؛
   هیچ سندی بدون رضایت روشن به سرویس بیرونی فرستاده نمی‌شود.
3. محدودیت اندازه و نوع فایل، اعتبارسنجی آرشیو DOCX و اجرای بدون
   دسترسی شبکه برای پردازش سند لازم است.
4. حساب کاربری، پرداخت و صف پردازش لایه‌های جدا هستند و به هستهٔ
   ترجمه دست نمی‌زنند.

## English

`--vectorize-figures` inventories embedded figures, traces SVG copies and
embeds each vector beside its original drawing (`asvg:svgBlip`); originals
are never removed. `--theme ocean|sunset|forest|royal` recolours headings
and equations and highlights note paragraphs while keeping body text
high-contrast. `--cover-title/--cover-author/--cover-subject` add a Persian
cover page and a standalone cover SVG.

No hosting has been bought and nothing is published. The Python core in
`src/stqa/` stays separate from CLI/web interfaces so it can later run
behind HTTPS with per-job temporary storage, upload limits, DOCX archive
validation and no outbound network access during document processing.
