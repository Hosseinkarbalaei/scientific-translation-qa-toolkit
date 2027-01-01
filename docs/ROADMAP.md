# Roadmap

## v0.1.0 — implemented
- Native PDF/DOCX extraction with evidence locations
- Scientific token, structural and layout audit
- Batch command, JSON and standalone HTML; monochrome SVG contour trace
- Original synthetic electrical-engineering exercises and tests

## v0.2.0 — implemented
- Engineering-focused bilingual EN/FA term bank spanning device physics/fabrication, circuits, signals, communication, control, power, electromagnetics and measurement.
- Validated editable JSON/CSV import/export, bilingual search, contextual notes and lexical advisory evidence.
- PDF or DOCX source against translated DOCX; term-bank section in QA reports.
- Experimental loopback-only local workspace for review uploads and terminology search; returns reports, not translation.

## v0.3.0 — release-ready on main, tag pending
- Implemented on main: non-destructive DOCX segmentation, stable locations, protected-node inventory, editable job JSON and structural/numeric validation with coverage counters.
- Package metadata reports 0.3.0. Qualification evidence (2027-01-02): 52 tests passed, 1 skipped; CLI smoke on synthetic fixtures (`segment`: 5 segments, 1 protected node; `job init`: 5 segments; `job validate`: no errors); wheel builds as `scientific_translation_qa-0.3.0-py3-none-any.whl`. A structurally valid pending job is not a completed translation.
- Remaining: create the v0.3.0 tag and GitHub Release with built artifacts and checksums. See [product direction](PRODUCT.md).

## v0.4.0 — implemented on main, tag pending
- `stqa job apply` reconstructs a translated DOCX copy from a validated job while copying protected OMML/drawing/hyperlink/field nodes from the source; source-hash pinning and placeholder validation run before applying.

## v0.5.0 — implemented on main, tag pending
- Opt-in adapters with data/cost disclosure: manual, offline glossary draft aid, local file import. No external service or data transfer. Resumable jobs keep human translations.

## v0.6.0 — implemented on main, tag pending
- Paper-to-Lab: offline interactive HTML from DOCX + job, with live tested equation models, breakdown warnings and document glossary.

## v0.7.0 — implemented on main, tag pending
- Real Word OMML equations generated from target formulas (`$...$`, display `$$...$$`, bare expressions) with fractions, powers, subscripts, roots and Greek/electrical symbols; Persian digits in prose and equations by default. See `docs/EQUATIONS.md`.

## Future work — NOT implemented
See [technical book translation workspace design](TRANSLATION_WEB_ROADMAP.md). Priorities include non-destructive reconstruction/formatting/equation preservation, manually approved translation import, opt-in engine adapters, human review and validated downloadable translated Word. Additional directions: OCR, unit conversion with explicit dimensional validation, term-bank quality evaluation, actual Word/PDF layout tests and multilingual report accessibility.

Potential research direction: quantify evidence-class precision/recall using independent synthetic and appropriately licensed examples; compare document-wide inventory against manually verified paragraph alignment. No claim of novelty or benchmark accuracy exists yet.
