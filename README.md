# Scientific Translation QA Toolkit

![Original conceptual project cover](docs/media/project-poster.svg)

*Original conceptual cover; not an application screenshot.*

[![CI](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/workflows/ci.yml)


**Local, evidence-oriented quality assurance for scientific PDF/DOCX → DOCX technical translations.**  
**ابزار کنترل کیفیت ترجمهٔ علمی، مستقل، محلی و مبتنی بر شواهد**

[English](#purpose) · [راهنمای فارسی](README.fa.md) · [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)

**Latest published: v0.2.0 · main: v0.3.0 release-ready, tag pending · Python 3.10+ · MIT**

[Download release](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/tag/v0.2.0) · [Current product direction](docs/PRODUCT.md) · [Main CI](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/runs/52964403706)

## Why I started this project

During my graduate studies in electrical engineering, I needed to translate and review a technical textbook into Persian without losing equations, units, technical terminology or layout. That practical need led me to build this early-stage toolkit. My goal is to grow it into a reliable open-source workspace for **engineering and technical book translation**, not a general-purpose machine translator. Contributions from engineers, translators and software developers are welcome, especially evidence-based terminology and reproducible tests.

## Purpose

Formal translation can accidentally change a minus sign, exponent, physical unit or paragraph direction. STQA is an offline review assistant for PDF or DOCX source documents and editable DOCX translations. It does **not** translate, automatically correct documents, or certify scientific accuracy.

| Capability | What it actually does |
|---|---|
| Numeric evidence | Compares exact decimal/scientific-number inventories, including Persian/Arabic digits, signs and explicit exponents |
| Unit evidence | Matches recognized literal scientific units and powers, case-sensitively; flags unmatched occurrences |
| Equation evidence | Preserves visible operator order/direction in textual candidates; counts OMML on DOCX |
| Bilingual engineering glossary | Search/edit/export the EN/FA term bank; lexical, context-aware advisory candidates separate from numeric flags |
| Local workspace | Optional loopback web interface for existing-translation review and glossary search, not a translation engine |
| Layout | Audits effective RTL and full justification in Arabic-script body paragraphs and table cells |
| PDF extraction | Native geometric text lines with page/bounding-box provenance; flags image-only or sparse-text pages |
| SVG line art | Generates closed vector contour paths from thresholded raster; optional real SVG rendering and mask comparison |
| Reporting | Structured JSON, offline HTML dashboard, batch manifest and local outputs |

## Downloads and version scope

| Published v0.2.0 asset | Download |
| --- | --- |
| Installable Python wheel | [wheel](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/scientific_translation_qa-0.2.0-py3-none-any.whl) |
| Reproducible project with synthetic fixtures | [source ZIP](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/Scientific-Translation-QA-v0.2.0-source.zip) |
| Editable engineering term bank | [CSV](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/Engineering-Term-Bank-v0.2.0.csv) |
| Integrity | [SHA256SUMS.txt](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/releases/download/v0.2.0/SHA256SUMS.txt) |

The latest published tag is v0.2.0 (commit `9f1c69c`). Its examples and release notes describe the earlier QA workflow. The verified main code baseline `70b47c50` contains additional DOCX segmentation and editable-job validation and passed the [hosted test workflow](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/runs/52964403706); package metadata on main now reports 0.3.0 and the v0.3 package is qualified for release, but no v0.3.0 tag or GitHub Release has been published yet.

## Quick start

Python 3.10+; install the downloaded v0.2.0 wheel for the released feature set, or install from this repository for the release-ready v0.3.0 feature set:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install .
stqa --version
```

Run the supplied **entirely original synthetic** electrical-engineering example:

```bash
stqa compare fixtures/source.pdf fixtures/translation.docx \
  --out out/review.json --html out/review.html
```

Open `out/review.html` locally in your browser. Use the category and search controls, then check source page/box or target paragraph/table location before editing. No server or API key is needed. See the pre-generated [sample report](examples/review.html) and [JSON evidence](examples/review.json).

The demonstration intentionally includes a donor-density discrepancy, differing unit exponents, a changed temperature, a changed capacitance unit written in Persian, two misformatted paragraphs, a native OMML equation, and one image-only PDF page. A run on the supplied fixtures yields **7 token review candidates, 4 layout flags, 1 scan candidate, and 3 separate lexical term advisories**. Seven flags do not mean seven proven scientific errors.

### Main-only experimental DOCX job workflow (unreleased)

After installing v0.3.0 from current main rather than the v0.2.0 wheel:

```bash
stqa segment fixtures/source.docx --out out/segments.json
stqa job init fixtures/source.docx --out out/job.json --source-language en --target-language fa
# Manually fill target_text for selected segments; retain all {{protected:...}} placeholders.
stqa job validate out/job.json --out out/job-validation.json
```

Inspect stable source locations, protected placeholders and numerical warnings before approving translation. Coverage and pending counts are reported independently: a structurally valid job may still contain zero translated segments. The validator does not establish scientific/linguistic correctness, protect an edited DOCX by itself, translate text, or reconstruct an output DOCX. See [product direction](docs/PRODUCT.md). Jobs and reports can contain extracted source text; keep private documents and outputs local.

### Batch mode

Create a JSON array with safe unique IDs and paths relative to the manifest:

```json
[
  {"id":"synthetic-pn-mos","source":"source.pdf","target":"translation.docx"}
]
```

```bash
stqa batch fixtures/batch.json --out-dir out/batch
```

Each job emits `.json`, `.html`, and an index containing completion/error status. Existing outputs are protected unless `--force` is specified; source and target are never edited. CLI exit status 0 means command completed, not that no flags exist; 1 means a batch contains failed jobs; 2 means command-level input/output/dependency error.

### Engineering terminology bank (new in v0.2.0)

The original EN/FA seed glossary contains **330 entries across nine electrical-engineering domains**, including semiconductor devices, fabrication, circuits, signals and systems, communications, control, power, electromagnetics and measurement. Each record has a stable ID, domain, preferred Persian equivalents, alternatives, aliases, original definitions and contextual notes. This is an expandable editorial resource, **not** an official terminology standard or automatic translation dictionary.

```bash
stqa glossary search "threshold voltage"
stqa glossary search "بهره" --domain circuits --json
stqa glossary export --format csv --out out/terms.csv
stqa glossary export --format json --out out/terms.json
stqa glossary validate --glossary-file out/terms.csv
stqa glossary check fixtures/source.pdf fixtures/translation.docx --out out/term-review.json
stqa compare fixtures/source.docx fixtures/translation.docx --out out/word-review.json --html out/word-review.html
```

The default comparison report includes a separate term-bank advisory; add `--no-glossary` to disable it, `--domain power` to scope it, or `--glossary-file out/terms.csv` to supply a validated replacement. For CSV editing, list fields are JSON arrays inside CSV cells. No listed Persian candidate found is a prompt to review, not a proof of mistranslation.

### Local review workspace

```bash
stqa serve --port 8765
```

Open `http://127.0.0.1:8765` on the same computer. Upload a source PDF/DOCX and an existing translated DOCX, preview and download the local QA report, and search terminology. File inputs are capped at 5 MiB each and processed in a temporary directory; stop the local server with Ctrl+C. The CLI remains the better route for large engineering books. This server only binds loopback and has no hosted service or translation engine.

**Future vision:** upload an original Word book, select target language and terminology preferences, preserve styles/equations/tables/figures and retrieve a reviewed translated Word file. That is a planned engine+workflow, *not implemented*. See [technical design](docs/TRANSLATION_WEB_ROADMAP.md).

### Real SVG trace

```bash
stqa trace fixtures/line_art.png --out out/line-art.svg \
  --metrics out/trace-metrics.json --verify
```

`--verify` uses an independently installed Inkscape if available; no binary is bundled. Without it, output is structurally validated and similarity is reported as unavailable/not requested. Try `--threshold 127` or `--invert` for contrasting originals. `--simplify 0.6` reduces contour points at the cost of possible detail loss. Default simplification is zero.

| Original synthetic circuit | Actual SVG contour output |
|---|---|
| ![Synthetic RC circuit](fixtures/line_art.png) | ![Traced RC circuit](examples/line-art.svg) |

The included line-art demo yields 21 contours / 942 vertices, one actual SVG path, and **1.0 foreground IoU** relative to its thresholded mask when rendered by Inkscape. This is not an accuracy claim for arbitrary scientific diagrams, colors, or circuit semantics.

## Test and regenerate

```bash
python -m pip install -e ".[dev]"
python scripts/make_fixtures.py
python fixtures/generate_line_art.py
python -m unittest discover -s tests -v
stqa compare fixtures/source.pdf fixtures/translation.docx --out out/test.json --html out/test.html
node scripts/check_report.mjs out/test.html  # optional JS smoke test; not browser layout verification
```

See [test evidence](docs/TESTING.md) and [limitations](docs/LIMITATIONS.md).

## Privacy and scope

- The tool processes files locally; no external network calls, telemetry or cloud APIs. The optional workspace uses loopback HTTP only.
- Reports include extracted evidence tokens and document locators, potentially sensitive. **Review before sharing.** Full document paragraphs and author metadata are not included by default.
- It is not a bilingual semantic aligner; document-wide multisets can miss local context mistakes. Literal units are not converted. Spelled-out units can remain unrecognized.
- OCR is not implemented in v0.2.0. A scanned page or raster equation needs visual inspection and appropriate OCR review.
- SVG trace is monochrome threshold geometry, not an AI reconstruction, source CAD, color-preserving Image Trace, editable text/semantic equations or validated measured curves.

## فارسی: خلاصه

ایدهٔ این ابزار از نیاز شخصی من در دورهٔ ارشد مهندسی برق به ترجمهٔ دقیق یک کتاب تخصصی و حفظ روابط، اصطلاحات و قالب Word آغاز شد. این پروژه در ابتدای راه، برای ترجمه و بازبینی کتاب‌های علمی و مهندسی طراحی شده و از مشارکت متخصصان، مترجمان فنی و توسعه‌دهندگان استقبال می‌کند.

این ابزار به جای ترجمه‌کردن، شواهدی از تغییر اعداد، واحدها، علائم و قالب‌بندی متن ارائه می‌دهد. برای نمونهٔ مصنوعی مدار و افزاره‌های نیمه‌رسانا، فایل گزارش HTML همراه با JSON تولید می‌شود. هیچ داده‌ای به سرویس خارجی ارسال نمی‌شود. نتیجهٔ بدون هشدار به معنی ترجمهٔ بی‌خطا نیست. برای جزئیات نصب، خروجی و محدودیت‌ها به [راهنمای فارسی](README.fa.md) مراجعه کنید.

## License

Original project code, docs and synthetic fixtures: MIT license; third-party dependencies remain under their own licenses. [Third-party notices](THIRD_PARTY_NOTICES.md). No book content, external images or proprietary project materials are included.
