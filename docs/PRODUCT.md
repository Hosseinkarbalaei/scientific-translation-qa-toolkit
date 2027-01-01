# Product direction

## Problem

Scientific and engineering translation breaks in places generic translators do
not protect: equations, numbers, units, references, tables, right-to-left
layout, and domain terminology. A translated document can read fluently while
being scientifically wrong.

## Product

A local-first workbench for translating and reviewing scientific DOCX
documents, starting with English to Persian engineering material. It protects
the parts that must not change, makes every automated claim auditable, and
keeps a human in control of meaning.

## Users

- Graduate students and researchers translating engineering chapters or papers.
- Technical translators who need numeric, equation and terminology checks.
- Instructors and editors reviewing Persian scientific documents.

## Workflow

1. Segment a source DOCX into stable paragraph/run units and inventory
   protected equations, drawings, hyperlinks and fields. (`stqa segment`)
2. Create an editable translation job with source text, placeholders, target
   fields and review status. (`stqa job init`)
3. Translate manually or through an explicitly approved adapter.
4. Validate placeholders, numeric preservation, coverage and review status.
   (`stqa job validate`)
5. Compare source and translation for numbers, equations, RTL layout and
   glossary consistency. (`stqa compare`)
6. Apply reviewed translations back into a new DOCX without touching the
   source. (`stqa job apply`)
7. Open the document as a living laboratory: translation beside live,
   tested equation models with breakdown warnings. (`stqa lab`)

## Principles

- Local first: no document leaves the machine unless the user explicitly
  chooses an external adapter and sees what will be sent.
- Evidence over confidence: every flag points to a location and a reason.
- No silent correction of scientific values.
- Synthetic fixtures only in the public repository.
- Portable files and readable source, so the work can continue across tools.

## Milestones

- v0.3: segmentation, protected-node inventory, editable jobs, validation.
- v0.4: apply reviewed translations to a new DOCX; preserve OMML and images;
  glossary conflict reporting.
- v0.5: optional translation adapters with data/cost disclosure, resumable
  jobs and per-segment review.
- v0.6: full local web workspace with side-by-side review and downloadable
  translated DOCX.
- Later: packaged desktop release, RTL document-health reports as a standalone
  product surface, and additional language pairs.
