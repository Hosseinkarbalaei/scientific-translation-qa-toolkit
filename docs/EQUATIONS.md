# Word equations and Persian digits

## فارسی

هنگام اعمال ترجمه با `stqa job apply`، فرمول‌ها به **Equation واقعی ورد**
(OMML) تبدیل می‌شوند، نه متن ساده، و عددهای متن فارسی با رقم فارسی نوشته
می‌شوند.

### قرارداد نوشتن فرمول در متن ترجمه

- فرمول داخل متن: `$C = \frac{\epsilon A}{d}$` یا `\(C = εA/d\)`
- فرمول نمایشی در خط جدا: `$$f_0 = \frac{1}{2\pi\sqrt{LC}}$$`
- عبارت ریاضی آشکار بدون نشانه هم تبدیل می‌شود، مثل
  `فرکانس f0 = 1/(2π√(LC)) و چگالی 1e16 cm^-3 است.`
- جملهٔ فارسی معمولی هرگز به معادله تبدیل نمی‌شود.

ساختارهای پشتیبانی‌شده: کسر (`a/b` و `\frac{a}{b}`)، توان (`x^2` و
`x^{10}`)، زیرنویس (`V_T` و `I_s`)، ریشه (`√(LC)` و `\sqrt{LC}`)،
حروف یونانی با نام یا نویسه (`\epsilon`، `ε`، `\Omega`، `Ω`)، نمادهای
`μ Δ π ∞ ≈ ≤ ≥ × ÷ ± −`، تابع‌هایی مثل `exp(...)` و نماد علمی `1e16`
که به صورت ۱۰ به توان ۱۶ نوشته می‌شود.

### رقم‌ها

- عدد متن فارسی: رقم فارسی، جداکنندهٔ اعشاری ٫ و هزارگان ٬
  (مثلاً ۳۰۰ و ۱٬۲۵۰٫۵).
- عدد داخل معادله: به‌صورت پیش‌فرض رقم فارسی؛ نمادها و متغیرها لاتین و
  یونانی می‌مانند. با `--equation-digits en` رقم داخل معادله لاتین می‌شود
  و با `--latin-digits` رقم متن هم لاتین می‌ماند.
- معادله‌های موجود سند و گره‌های محافظت‌شده دست نمی‌خورند.
- فرمول ناقص سند را خراب نمی‌کند؛ به متن ساده برمی‌گردد و در گزارش
  اعمال ترجمه هشدار ثبت می‌شود.

## English

`stqa job apply` turns formulas into real Word equations (OMML), not plain
text, and writes Persian prose digits by default.

- Inline: `$C = \frac{\epsilon A}{d}$` or `\(C = εA/d\)`
- Display: `$$f_0 = \frac{1}{2\pi\sqrt{LC}}$$`
- Bare unambiguous expressions such as `f0 = 1/(2π√(LC))` and
  `1e16 cm^-3` are converted too; ordinary prose is not.
- Supported: fractions, powers, subscripts, roots, Greek letters,
  electrical symbols (Ω μ ε Δ π ∞ ≈ ≤ ≥ × ÷ ± −), `exp(...)`-style
  functions and scientific notation.
- Digits inside equations are Persian by default; use
  `--equation-digits en` for Latin equation digits and `--latin-digits`
  to keep Latin prose digits.
- Existing protected equations are copied unchanged. A malformed formula
  falls back to plain text with a warning in the apply report instead of
  corrupting the document.

### ساختارهای پیشرفته

- انتگرال و مجموع و ضرب با حدود: `$\int_{0}^{\infty} e^{-x} dx$`،
  `$\sum_{k=1}^{n} k^2$`
- حد: `$\lim_{x \to 0} \frac{\sin x}{x}$`
- ماتریس: `$\matrix{a & b; c & d}$`
- بردار و کلاه و خط بالا: `$\vec{E}$`، `$\hat{n}$`، `$\bar{x}$`
- قدر مطلق و کروشه: `$|x - y|$`، `$[a + b]$`
- درجه و درصد فارسی: `$45°$`، `$92%$` که ٪ نوشته می‌شود.
- تابع‌ها: `sin cos tan log ln exp` و واحدها و پیشوندهای SI مثل
  `GHz`، `uH`، `ns` و `eV`.

### شماره‌گذاری و ارجاع

معادلهٔ نمایشی به‌صورت خودکار شمارهٔ فارسی می‌گیرد. برای ارجاع، بعد از
معادله برچسب بگذارید و در متن ارجاع دهید:

```text
رابطهٔ ظرفیت: $$C = \frac{\epsilon A}{d}$$ {#eq:cap}
همان‌طور که در رابطهٔ \eqref{cap} دیدیم...
```

ارجاع به برچسب ناشناخته در گزارش اعمال ترجمه هشدار می‌گیرد و به‌صورت
(؟) نوشته می‌شود. گزارش اعمال، فهرست همهٔ معادله‌های تبدیل‌شده یا
برگشته به متن ساده را با محل قطعه نگه می‌دارد.

### قالب‌بندی فارسی متن

- نیم‌فاصله در «می‌شود» و جمع «ها» اصلاح می‌شود.
- بین عدد و واژهٔ فارسی فاصله گذاشته می‌شود و فاصلهٔ اضافی پیش از
  نشانه‌های نگارشی فارسی حذف می‌شود.
- پاراگراف فارسی راست‌چین و تراز دوطرفه می‌شود؛ معادله داخل همان
  پاراگراف به‌صورت Equation ورد می‌نشیند.
