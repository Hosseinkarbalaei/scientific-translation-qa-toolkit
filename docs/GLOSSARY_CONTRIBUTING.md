# Contribute engineering terminology

This bank is an original, editable EN/FA seed glossary. It is not official terminology or a universal language authority. Engineers and translators can help by proposing a narrowly scoped meaning, a preferred Persian equivalent, established alternatives and context-specific caveats.

## Schema

Domain files live in `src/stqa/data/` as JSON arrays. Each entry has exactly these fields:

- `id`: stable unique lowercase ASCII identifier, e.g. `semi-depletion-region`.
- `domain`: one of semiconductor, fabrication, circuits, signals, communications, control, power, electromagnetics, measurement.
- `term_en`, `aliases_en`: English term and alternate spellings/acronyms; use explicit acronym casing.
- `preferred_fa`, `alternatives_fa`: arrays of Persian equivalents; alternatives may be appropriate in a different region or context.
- `definition_en`: short independent, original definition (no proprietary textbook quote).
- `notes_fa`: technical caveat or usage note in Persian.
- `context_en`: concise domain-specific example/usage context, not a copied textbook sentence.

For a new sense, create a separate stable ID and context rather than declaring one universal translation. Do not replace all prior senses; preserve alternate common conventions. Avoid unverified claims of standards compliance. Cite public terminology standards in discussion if you actually consulted them, but do not reproduce proprietary glossary text.

## Reviewing edits

1. Export the current bank to editable CSV/JSON:
```bash
stqa glossary export --format json --out out/terms.json
stqa glossary export --format csv --out out/terms.csv
stqa glossary validate --glossary-file out/terms.csv
```
2. CSV arrays are JSON literals contained within quoted cells. Preserve Unicode UTF-8 and do not convert IDs or case-sensitive abbreviations.
3. A reviewer familiar with the engineering domain and Persian usage inspects definition, domain, preferred/alternative terms and contextual ambiguity; avoid mechanically approving a proposed equivalence.
4. Add a synthetic test where the sense is ambiguous or a valid alternative is present. Run `python -m unittest discover -s tests -v`.
5. Track change/version in CHANGELOG. A user-supplied custom bank is not published automatically; review and remove any sensitive text.

## Interpretation
A preference found somewhere in the translation is not proof of matching meaning locally. Absence could be paraphrase or inflection. The tool does not substitute terms automatically.
