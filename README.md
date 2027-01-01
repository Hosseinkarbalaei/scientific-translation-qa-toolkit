# Scientific Translation QA Toolkit

![STQA banner](docs/media/banner.svg)

[![CI](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Hosseinkarbalaei/scientific-translation-qa-toolkit/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-green)
![Local-first](https://img.shields.io/badge/local--first-no%20cloud-teal)

**A local-first workbench for translating and reviewing scientific and engineering documents — built so equations, numbers, units, figures and Persian layout survive the journey.**

**میزکار محلی ترجمه و بازبینی اسناد علمی و مهندسی؛ طوری ساخته شده که معادله، عدد، واحد، شکل و چیدمان فارسی در مسیر ترجمه سالم بمانند.**

[فارسی](README.fa.md) · [Product direction](docs/PRODUCT.md) · [Roadmap](docs/ROADMAP.md) · [Equations](docs/EQUATIONS.md) · [Graphics & deployment](docs/GRAPHICS_AND_DEPLOYMENT.md) · [Limitations](docs/LIMITATIONS.md)

> Current version on `main`: **v0.7.0**. The latest published GitHub Release is still v0.2.0; v0.3.0–v0.7.0 are implemented and tested on `main` and awaiting tagged releases.

## Why this exists

During graduate studies in electrical engineering, translating a technical textbook into Persian kept breaking the things that matter most: a minus sign, an exponent, a unit, an equation, a figure, a right-to-left paragraph. Generic translators produce fluent text that can be scientifically wrong. STQA keeps a human in control of meaning and protects everything that must not change.

## What it does

| Capability | Detail |
|---|---|
| **Segmentation** | Splits a DOCX into stable paragraph/run segments and inventories protected equations, drawings, hyperlinks and fields by hash |
| **Editable jobs** | Reviewable JSON jobs with source text, placeholders, target fields and review status; resumable |
| **Validation** | Placeholder preservation, numeric-value changes, coverage and status checks — flags, never silent corrections |
| **Apply to Word** | Writes a translated DOCX copy; protected nodes are copied from the source, the source is never modified |
| **Real Word equations** | `$...$`, `\(...\)`, display `$$...$$` with automatic Persian numbering, labels and `\eqref{}` become editable OMML — fractions, powers, subscripts, roots, Greek and electrical symbols, integrals, sums, matrices |
| **Persian typography** | Persian digits in prose and equations, Persian decimal/thousands separators, RTL and full justification |
| **Vector figures** | Extracts figures, traces SVG copies and embeds each vector beside its original; originals are kept |
| **Colour & cover** | Four colour themes for headings/equations/notes and a generated Persian book cover |
| **Paper-to-Lab** | One offline Persian HTML laboratory: translation beside live equation models with sliders, charts and model-breakdown warnings |
| **Evidence QA** | Compares source and translation for numbers, units, equation hints, RTL layout and glossary consistency, with locations |
| **Engineering glossary** | 330-entry EN/FA electrical-engineering term bank, searchable and exportable as CSV/JSON |
| **Local workspace** | Optional loopback-only web UI for review and glossary search |

## Workflow

![STQA architecture](docs/media/architecture.svg)

```mermaid
flowchart LR
    A[Source DOCX] --> B[stqa segment]
    B --> C[stqa job init]
    C --> D[Translate & review]
    D --> E[stqa job validate]
    E --> F[stqa job apply]
    F --> G[Translated DOCX<br/>OMML equations · Persian digits<br/>vector figures · theme · cover]
    D --> H[stqa lab]
    H --> I[Paper-to-Lab HTML<br/>live equation models]
    A --> J[stqa compare]
    G --> J
    J --> K[Evidence report<br/>JSON + HTML]
```

## Quick start

Python 3.10+:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
python -m pip install .
stqa --version
```

Run the complete synthetic example:

```bash
stqa segment fixtures/source.docx --out out/segments.json
stqa job init fixtures/source.docx --out out/job.json --source-language en --target-language fa
# Fill target_text in out/job.json; keep every {{protected:...}} placeholder exactly once.
stqa job validate out/job.json --out out/job-validation.json
stqa job apply fixtures/source.docx out/job.json --out out/translated.docx \
  --theme ocean --vectorize-figures --cover-title "عنوان کتاب"
stqa lab fixtures/source.docx out/job.json --out out/paper-to-lab.html
stqa compare fixtures/source.pdf out/translated.docx --out out/review.json --html out/review.html
```

Writing formulas in the job file:

```text
ظرفیت خازن از رابطهٔ $C = \epsilon A / d$ به دست می‌آید و در دمای ۳۰۰ کلوین برابر ۱۲ نانوفاراد است.
$$f_0 = \frac{1}{2\pi\sqrt{LC}}$$ {#eq:resonance}
فرکانس تشدید در رابطهٔ \eqref{resonance} داده شده است.
```

See [docs/EQUATIONS.md](docs/EQUATIONS.md) for the full formula contract.

## More commands

```bash
stqa glossary search "threshold voltage"
stqa glossary export --format csv --out out/terms.csv
stqa trace fixtures/line_art.png --out out/line-art.svg --metrics out/trace.json --verify
stqa batch fixtures/batch.json --out-dir out/batch
stqa serve --port 8765          # loopback only: http://127.0.0.1:8765
```

| Original synthetic circuit | Traced SVG output |
|---|---|
| ![Synthetic RC circuit](fixtures/line_art.png) | ![Traced RC circuit](examples/line-art.svg) |

## Principles

- **Local first.** No document leaves the machine; no telemetry, no cloud API. External adapters are refused without explicit data/cost disclosure.
- **Evidence over confidence.** Every flag points to a location and a reason.
- **No silent correction** of scientific values, ever.
- **Synthetic fixtures only** in this repository; private documents never belong here.
- **Portable.** Readable Python source and plain JSON jobs, continuable across tools and AIs. See [AGENTS.md](AGENTS.md).

## Honest limitations

STQA does not certify translation accuracy and does not replace a human reviewer. OCR is not implemented; scanned pages need visual inspection. Equation models in Paper-to-Lab are educational and carry breakdown warnings. Full details: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Tests

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

Current evidence: **80 tests passed, 1 skipped**, plus end-to-end CLI runs on synthetic fixtures. See [docs/TESTING.md](docs/TESTING.md).

## Roadmap

- Tagged releases for v0.3.0–v0.7.0 with built artifacts and checksums
- Hosted workspace when funding allows: accounts, job queue, downloadable translated DOCX ([deployment notes](docs/GRAPHICS_AND_DEPLOYMENT.md))
- More Paper-to-Lab models, OCR review path, additional language pairs

## License

MIT. Original code, docs and synthetic fixtures; third-party dependencies keep their own licenses ([notices](THIRD_PARTY_NOTICES.md)). Contributions from engineers, translators and developers are welcome.
