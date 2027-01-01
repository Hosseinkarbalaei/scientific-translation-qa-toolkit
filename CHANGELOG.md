# Changelog

## 0.7.0 — 2027-01-02
- Real Word equations on apply: `$...$`, `\(...\)`, `$$...$$` and bare unambiguous expressions in target text become OMML (`m:oMath`/`m:oMathPara`) with fractions, powers, subscripts, roots, Greek letters and electrical symbols, instead of plain text. See `docs/EQUATIONS.md`.
- Graphics: `--vectorize-figures` extracts and inventories figures, traces SVG copies and embeds each vector beside its original (`asvg:svgBlip`, originals kept); `--theme` colour themes for headings/equations/notes; `--cover-title` Persian book cover page plus standalone cover SVG. See `docs/GRAPHICS_AND_DEPLOYMENT.md` for the future hosting path (nothing published).
- Persian digits by default in translated prose and inside equations, with Persian decimal/thousands separators; `--equation-digits en` and `--latin-digits` opt out. Malformed formulas fall back to plain text with an apply-report warning instead of corrupting the document.

## 0.6.0 — 2027-01-02
- Paper-to-Lab (`stqa lab`): builds one self-contained offline Persian HTML laboratory from a source DOCX and its translation job — segments beside translations, protected-node markers, live engineering equation models with sliders, charts and model-breakdown warnings, and the document's own bilingual glossary.
- Five tested models: Shockley diode, parallel-plate capacitance, Ohm's law/Joule heating, LC resonance and p–n depletion width. Python and generated-JavaScript evaluations are cross-checked in tests.
- No external requests, tracking or server; translation accuracy remains a human judgement.

## 0.5.0 — 2027-01-02
- Added opt-in translation adapters (`stqa job translate`): manual, offline glossary draft aid and local file import, each with explicit data/cost disclosure printed before running. No adapter sends data externally; external adapters are refused without confirmed disclosure.
- Jobs are resumable: existing human translations are kept by default and adapter history is recorded in the job file.

## 0.4.0 — 2027-01-02
- Added `stqa job apply`: writes a translated DOCX copy from a validated job, copying protected equations, drawings, hyperlinks and fields from the source at placeholder positions; the source is never modified and untranslated segments are reported as skipped.
- Persian/Arabic-script paragraphs applied from a job receive RTL direction and full justification.

## 0.3.0 — 2027-01-02
- Added `stqa segment`: non-destructive DOCX paragraph/run segmentation with stable location IDs, source SHA-256 pinning, placeholder text and a hashed protected-node inventory (equations, drawings, hyperlinks and fields). Segmentation only; no translation is performed.
- Added editable translation jobs: `stqa job init` creates a reviewable job file from a DOCX, and `stqa job validate` checks coverage, protected-placeholder preservation and numeric-value changes without silently correcting them.
- Added `docs/PRODUCT.md` defining the local-first scientific translation workbench, its users, workflow and milestones.

## 0.2.0
- Introduced expandable original EN/FA engineering glossary: search, validate, export CSV/JSON, and independent lexical term-bank advisory.
- Added DOCX source support, glossary integration into report, optional domain filter/custom glossary.
- Added a loopback-only experimental QA workspace for existing translation review and glossary search, not a translation engine.
- README now describes graduate-engineering textbook translation motivation, specialization and contributor invitation; documented future DOCX→translated DOCX architecture and manual review gates.

## 0.1.0
- Initial native extraction, scientific evidence comparison, RTL/justify audit, batch reports, standalone HTML, true SVG contour trace.
- Original synthetic electrical engineering fixtures and deterministic generators.
- Automated unit, integration and optional independent-render tests.
- Explicit limitations, privacy and dependency notices.
