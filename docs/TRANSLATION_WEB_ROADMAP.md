# Technical-book translation workspace: proposed design

## Personal motivation and scope

The project began with a graduate electrical-engineering textbook translation need. The intended product is a specialist engineering translation workstation with a reviewable EN/FA term bank and preservation of document structure and scientific notation.

**Current v0.2.0 functionality:** local QA only. The user can review an existing translated DOCX against source PDF or DOCX, explore/edit terminology and export reports. The optional `stqa serve` endpoint runs the existing QA engine on loopback, accepts two files temporarily and returns HTML/JSON. It does not return a translated DOCX. No external LLM provider, OCR service, hosted upload, account or payment integration is enabled.

Current main (unreleased v0.3 work): DOCX segmentation and protected-node inventory, editable translation job JSON and structural/numeric validation are implemented. This is preparation for a human translation workflow, not a translation engine or a DOCX-output feature. See [product direction](PRODUCT.md).

## Target workflow (future; steps already implemented on main are identified above)

```mermaid
flowchart LR
  A[Source Word upload] --> B[Read-only DOCX package parser]
  B --> C[Segment text with protected IDs]
  G[Versioned EN/FA glossary] --> D[Translation backend adapter]
  C --> D
  D --> E[Review and terminology conflict queue]
  E --> F[Patch only approved text runs]
  F --> H[Structural preservation and numeric audit]
  H --> I[Human approve + render review]
  I --> J[Download translated Word]
```

1. **Input boundary:** accept authorized DOCX only; copy read-only, cap size, validate ZIP structure and relationships, reject embedded macros, encrypted archives and suspicious external relationships. Parse text using stable body/table/cell/paragraph/run IDs; collect inline vs floating figures, styles, fields, headers, notes, hyperlinks and OMML separately. Preserve original file hash.
2. **Translation segmentation:** provide a read-only list of translatable text spans with language, adjacent context, terminology domain hints, glossary candidate IDs. Never send binary objects, author comments, hidden revision text or unrelated metadata to an engine unless specifically necessary and authorized. Protect mathematical variables, equation nodes, hyperlinks, citation markers and units with stable typed placeholders. Reject backend output that loses/duplicates placeholders.
3. **Backend adapter:** a provider-independent protocol accepting text segment, selected language, glossary candidate list and context, returning candidate translation plus uncertainty. Start with manual/imported text; add optional approved local model or explicitly selected external provider later. Do not silently transfer documents or switch providers. For external engines, disclose data destinations, retention and costs; obtain appropriate authorization. No key storage by default.
4. **Review:** show source span, candidate translation, matched numbers/units/operators and competing terms. Explicitly distinguish human-approved from provisional spans; allow editing term-bank version or custom project glossary without overwriting defaults.
5. **DOCX construction:** operate on a duplicate OPC ZIP, not regenerate the entire document from scratch. Patch only allowed text runs or text elements while preserving media bytes, relationships, paragraph/table styles, numbering, headers/footnotes, revision/field boundaries. Translate equation labels only when approved. Never translate OMML symbol trees by default; preserve complete `m:oMath` and `m:oMathPara` XML subtree byte/semantic hashes and package relationships. Retain Latin scientific identifiers and typography, apply RTL and justification only to appropriate target prose (not formulas or intentional caption alignment).
6. **Validation gates:** package integrity, no missing/added protected objects, equation inventory and canonical XML hash equality, media/relationship consistency, numeric/unit/terminology advisory, visual page-by-page rendering comparison, layout overflow checks. For unsupported styles, floating figures, fonts, tables, footnotes or missing glyphs, mark unresolved instead of silently editing. A human approves the final translated DOCX; a clean heuristic report is not a certification.
7. **Export:** return a new translated DOCX, optional change manifest with segment IDs/approvals and source hash, QA report and unresolved items. Delete temporary working files after download according to explicit retention policy. Do not expose user book content to public repositories.

## Development milestones
- v0.3 (unreleased main work): structured DOCX segmentation, protected-node inventory, editable jobs and structural/numeric validation implemented with synthetic fixtures; package release qualification pending.
- v0.4: manual translation-import adapter, protected-run patching, bilingual glossary conflicts, OMML and image preservation checks.
- v0.5: opt-in translation adapter, token/cost disclosure, per-segment review and resumable local jobs.
- v0.6: full local web UI with progress, glossary management, side-by-side layout review and downloadable translated DOCX.
- Later: access-controlled deployment only after independent security/privacy review, rate limits, quotas, file retention controls, artifact integrity and actual Word compatibility tests.

## Current local workspace security notes
The experimental review server binds 127.0.0.1, does not accept external host headers, uses a per-process request token, caps uploads, processes temporary files, avoids request logs and external network calls, and has no shared hosting or authentication. It is for a single trusted user on their own computer; not a public multi-user service. It does not support malware analysis or protect against all malicious documents. Keep parsers updated; never expose the loopback port via a tunnel or reverse proxy. Large books belong in the CLI while the web UI is a small-file proof-of-concept.
