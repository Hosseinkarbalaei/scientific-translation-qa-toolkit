# ابزار کنترل کیفیت ترجمهٔ علمی (STQA)

![پوستر مفهومی اختصاصی پروژه](docs/media/project-poster.svg)

*پوستر مفهومی اصیل، نه تصویر محیط اجرا.*

[![CI](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/workflows/ci.yml)


آخرین نسخهٔ منتشرشده ۰٫۲٫۰ است. شاخهٔ main شامل نسخهٔ ۰٫۳٫۰ آمادهٔ انتشار است؛ شمارهٔ بسته ۰٫۳٫۰ شده ولی هنوز تگ و Release آن ساخته نشده است. این ابزار Python مستقل برای کنترل علمی و ساختاری ترجمهٔ اسناد است.

## چرا این پروژه را شروع کردم؟

هنگام تحصیل در دورهٔ ارشد مهندسی برق، برای ترجمهٔ یکی از کتاب‌های تخصصی به فارسی به ابزاری نیاز داشتم که اصطلاحات، روابط، واحدها و قالب Word را با دقت بیشتری بررسی کند. همین نیاز عملی باعث شروع این پروژه شد. هدف، توسعهٔ یک ابزار متن‌باز تخصصی برای کتاب‌های علمی و مهندسی است، نه مترجم عمومی. از مشارکت متخصصان برق، مترجمان فنی و توسعه‌دهندگان برای بهبود واژه‌نامه، دادهٔ آزمایشی و کد استقبال می‌کنم.

## مسئله و کاربرد

در ترجمهٔ متن‌های الکترونیک، خطای کوچک مانند تغییر 10^16 به 10^15، تغییر واحد یا حذف علامت منفی ممکن است مفهوم فیزیکی را تغییر دهد. این ابزار متن PDF یا DOCX مبدأ و DOCX مقصد را به صورت محلی استخراج می‌کند و مواردی که نیاز به بررسی دارند همراه با محل تقریبی آن‌ها نشان می‌دهد؛ **درستی علمی یا کیفیت ادبی ترجمه را تضمین نمی‌کند.**

- مقایسهٔ موجودی اعداد و واحدهای صریح و تشخیص ابهام ممیز/جداکنندهٔ هزارگان.
- شناسایی اختلاف عملگرهای متنی و شمارش معادلات بومی Word بدون حدس رابطه.
- بررسی راست‌به‌چپ و Justify پاراگراف‌های فارسی/عربی، از جمله سلول‌های جدول و برخی ارث‌بری‌های سبک.
- تشخیص صفحهٔ فاقد متن قابل استخراج و ارائهٔ هشدار نیاز به OCR یا بازبینی تصویری.
- تبدیل تصویر خطی تک‌رنگ به SVG واقعی با مسیرهای برداری (نه تصویر جاسازی‌شده).
- JSON، داشبورد HTML مستقل، و پردازش گروهی مبتنی بر manifest.
- بانک اصطلاحات قابل گسترش انگلیسی‌ـ‌فارسی مهندسی برق با معادل‌های زمینه‌مند، جست‌وجو، خروجی CSV/JSON و بررسی واژگانی مشورتی.

## دانلود نسخهٔ منتشرشده

[Release v0.2.0](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/tag/v0.2.0) · [فایل نصب wheel](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/scientific_translation_qa-0.2.0-py3-none-any.whl) · [ZIP سورس](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/Scientific-Translation-QA-v0.2.0-source.zip) · [بانک اصطلاحات CSV](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/Engineering-Term-Bank-v0.2.0.csv) · [هش‌ها](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/SHA256SUMS.txt)

نسخهٔ منتشرشده بر commit `9f1c69c` است. شاخهٔ main در commit `70b47c50` دارای قابلیت جدید بخش‌بندی DOCX و کار ترجمه است؛ [آزمون خودکار main](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/runs/52964403706) موفق بود، این قابلیت‌ها در بستهٔ ۰٫۳٫۰ آمادهٔ انتشارند ولی هنوز در wheel منتشرشدهٔ ۰٫۲٫۰ نیستند.

## اجرا

```bash
python -m pip install .
stqa compare fixtures/source.pdf fixtures/translation.docx --out out/review.json --html out/review.html
stqa batch fixtures/batch.json --out-dir out/batch
stqa trace fixtures/line_art.png --out out/circuit.svg --metrics out/trace.json --verify
```

گزارش HTML را با مرورگر محلی باز کنید و روی هر شواهد، شمارهٔ صفحه یا محل پاراگراف را با اصل سند تطبیق دهید. نمونهٔ PN/MOS کاملاً فرضی و برای تست طراحی شده است؛ عددها دادهٔ واقعی آزمایشگاهی نیستند. نمونهٔ خطی نیز یک مدار RC مستقل است، نه شکل استخراج‌شده از کتاب.

در نمونه، ۷ مورد اختلاف توکن، ۴ پرچم قالب‌بندی، یک صفحهٔ نیازمند بررسی استخراج و ۳ شواهد واژگانی جداگانه دیده می‌شود. تشخیص توکن هرگز به معنی خطای قطعی نیست. `--verify` در صورت وجود Inkscape رندر مستقل بردار را با ماسک دودویی مرجع مقایسه می‌کند؛ نبود آن با وضعیت شفاف گزارش می‌شود.

## قابلیت آزمایشی main: بخش‌بندی و کار ترجمه (هنوز منتشر نشده)

پس از نصب از سورس current main، نه wheel نسخهٔ منتشرشده:

```bash
stqa segment fixtures/source.docx --out out/segments.json
stqa job init fixtures/source.docx --out out/job.json --source-language en --target-language fa
# فیلد target_text را دستی پر کنید و جای‌نگهدارهای protected را عیناً حفظ کنید.
stqa job validate out/job.json --out out/job-validation.json
```

آزمون ساختاری موفق لزوماً به معنی تکمیل ترجمه نیست؛ تعداد بخش‌های ترجمه‌شده و در انتظار جداگانه گزارش می‌شوند. اعتبار علمی، ترجمهٔ خودکار یا ساخت Word ترجمه‌شده هنوز ارائه نمی‌شود. فایل کار و گزارش ممکن است حاوی متن خصوصی باشند؛ آن‌ها را محلی نگه دارید. [مسیر محصول](docs/PRODUCT.md).

## بانک اصطلاحات و محیط محلی

```bash
stqa glossary search "threshold voltage"
stqa glossary search "بهره" --domain circuits
stqa glossary export --format csv --out out/terms.csv
stqa glossary validate --glossary-file out/terms.csv
stqa glossary check fixtures/source.pdf fixtures/translation.docx --out out/term-review.json
stqa serve --port 8765
```

با بازکردن http://127.0.0.1:8765 محیط بررسی محلی در دسترس است؛ فایل مبدأ و ترجمهٔ موجود را انتخاب می‌کنید و خروجی **گزارش کنترل کیفیت** دریافت می‌کنید، نه ترجمهٔ خودکار. هر فایل در محیط محلی حداکثر ۵ MiB و موقت است؛ برای کتاب بزرگ از CLI استفاده کنید.

بانک واژهٔ اولیه ۳۳۰ مدخل اصیل در ۹ حوزه دارد، شامل نیمه‌رسانا، فناوری ساخت، مدار، سیگنال، مخابرات، کنترل، قدرت، الکترومغناطیس و اندازه‌گیری است. معادل‌های پیشنهادی قطعی نیستند؛ زمینه را بررسی کنید و برای معادل درست دلایل و مثال مستقل ارائه دهید. با CSV/JSON می‌توانید بانک خودتان را گسترش دهید.

**چشم‌انداز نهایی:** یک محیط تحت وب که کاربر فایل Word مبدأ را بارگذاری کند، زبان مقصد و واژه‌نامه را انتخاب کند و پس از کنترل حفظ معادلات و قالب‌بندی، Word ترجمه‌شده دریافت کند. موتور ترجمه و بازسازی Word هنوز پیاده نشده‌اند؛ [طراحی و مراحل توسعه](docs/TRANSLATION_WEB_ROADMAP.md) را ببینید.

## محدودیت‌ها

- استخراج PDF ممکن است ترتیب چندستونی، زیرنویس، توان‌ها یا نمادها را ناقص بخواند. OCR خودکار در این نسخه پیاده نشده است.
- مقایسه در مقیاس سند است، نه هم‌ترازی معنایی بندبه‌بند؛ واحدهای نوشته‌شده به زبان فارسی یا تبدیل‌های معتبر واحد ممکن است پرچم بخورند. این ابزار به صورت خودکار ترجمه یا اصلاح نمی‌کند.
- بررسی RTL و Justify مبتنی بر ویژگی‌های XML است، نه نمایش واقعی Word. عنوان/شرح شکل می‌تواند عمداً مرکزچین باشد. معادلات تصویری و OMML نیاز به بازبینی علمی دارند.
- ردیابی برداری برای تصاویر خطی تک‌رنگ و هندسهٔ تصویر نمونه مناسب است؛ رنگ، جزئیات ضعیف و روابط معنایی مدار ممکن است از دست بروند. متن شکل به مسیر هندسی تبدیل می‌شود، نه رشتهٔ تایپی قابل ویرایش.
- متن کامل سند یا مشخصات نویسنده در گزارش پیش‌فرض قرار نمی‌گیرد، اما شواهد استخراج‌شده ممکن است خصوصی باشند؛ قبل از اشتراک فایل گزارش را بررسی کنید.

## ساخت و آزمون

```bash
python -m pip install -e ".[dev]"
python scripts/make_fixtures.py
python -m unittest discover -s tests -v
```

برای معماری، برنامهٔ توسعه و آزمون‌ها به [README انگلیسی](README.md) مراجعه کنید. همهٔ نمونه‌های منتشرشدنی این پروژه مستقل و مصنوعی‌اند.
