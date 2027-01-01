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

## Main — unreleased v0.3 milestones
- Implemented on main: non-destructive DOCX segmentation, stable locations, protected-node inventory, editable job JSON and structural/numeric validation with coverage counters.
- Current package metadata remains 0.2.0; these features have not been released as v0.3. A structurally valid pending job is not a completed translation.
- Remaining: qualify the complete v0.3 package and document the exact test/fixture evidence before tagging. See [product direction](PRODUCT.md).

## Future work — NOT implemented
See [technical book translation workspace design](TRANSLATION_WEB_ROADMAP.md). Priorities include non-destructive reconstruction/formatting/equation preservation, manually approved translation import, opt-in engine adapters, human review and validated downloadable translated Word. Additional directions: OCR, unit conversion with explicit dimensional validation, term-bank quality evaluation, actual Word/PDF layout tests and multilingual report accessibility.

Potential research direction: quantify evidence-class precision/recall using independent synthetic and appropriately licensed examples; compare document-wide inventory against manually verified paragraph alignment. No claim of novelty or benchmark accuracy exists yet.
