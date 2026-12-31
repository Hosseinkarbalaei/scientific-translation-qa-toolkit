# Architecture and data flow

```mermaid
flowchart LR
  P[Source PDF] --> D[Native document extraction]
  W[Translation DOCX] --> D
  D --> N[Scientific token inventories]
  D --> R[RTL and paragraph audit]
  N --> Q[JSON review evidence]
  R --> Q
  Q --> H[Offline HTML dashboard]
  I[Original line-art raster] --> T[Threshold + contour geometry]
  T --> S[SVG actual paths]
  S --> V[Optional independent Inkscape comparison]
```

Modules:

- `documents.py`: PDF geometric line extraction via pdfplumber, DOCX structure via python-docx, block indexing/provenance, style-based direction and justification.
- `compare.py`: Unicode normalization for selected scientific tokens, exact Decimal canonicalization, literal case-sensitive units, multiset differences and candidate equations. No semantic matching.
- `trace.py`: monochrome foreground threshold (Otsu or manual), graph of directed pixel-boundary edges, closed contour loops, optional simplification, even-odd fill, strict SVG path-only validation, optional independent binary-mask fidelity test.
- `report.py`: evidence assembly and self-contained HTML with escaped embedded JSON and DOM textContent, filters, audit details.
- `cli.py`: public command argument parsing, protected outputs, batch per-job status and explicit error exit codes.

The default report excludes whole extracted text blocks and file/author metadata. Numeric token evidence may overlap private input contents. All outputs remain local unless a user chooses to share them.

## JSON contract v1.0

Top-level keys: `schema_version`, `tool_version`, `disclaimer`, `source`, `target`, `comparison`. Document sections contain format, audit, warnings, provenance and block count. Findings include category, severity, message, and source/target token evidence. Block indices are zero-based, PDF page numbers one-based; DOCX locations use body/table/row/cell paths. The layout audit stores direct or inherited evidence where available. Token inventories may include multiple candidate occurrences: they are not pairwise alignments.

See `examples/review.json` for a fully generated example.

## Security boundaries

Inputs are read-only; CLI rejects same input/output paths and existing outputs without --force. Batch safe IDs mitigate path traversal. DOCX archive size capped in extraction. Trace pixel and edge caps limit worst-case complexity. SVG content generated from coordinate paths only. No file contents execute as code. The HTML uses textContent and escaped JSON, never interpolates report tokens as HTML. This is not a sandbox for malformed third-party documents; use maintained parser versions and isolate untrusted files.

## Validation strategy

Synthetic source with deliberate discrepancies, document styles, native equation and image-only page. Independent contour rendering via optional Inkscape; tests cover boundaries and holes, deterministic synthetic random masks, CLI and batch behavior. Browser visual testing is separate from JavaScript logic smoke tests.

## v0.2.0 engineering term bank and optional local web interface
- `glossary.py`: packaged versioned original JSON domain records, validation, EN/FA search, editable roundtrip CSV/JSON exports and document-wide lexical candidate evidence. It is a separate `glossary` report section and does not increase or redefine numeric evidence flags.
- `web.py`: loopback-only HTTP workspace using Python standard library, per-process request token, defensive upload cap, ephemeral processing, existing QA and term search APIs. It returns HTML/JSON only.
- `report.py` schema version 1.1 adds optional advisory section: summary, term IDs, preferred and alternative evidence, original definitions, context peers and limitations. The v1.0 numeric comparison nested schema is unchanged.
- Source can now be PDF or DOCX. DOCX source receives the same extraction and structure audit; no translation generation or patching is performed.
