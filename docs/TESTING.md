# v0.2.0 test evidence

Local Python 3.12.16, pdfplumber 0.11.9, python-docx 1.2.0, Pillow 13.0.0, NumPy 2.3.5, ReportLab 4.4.10.

- **48/48 unittest tests passed**: all 32 prior regression tests plus glossary schema validation, bilingual search, contextual ambiguity, Persian normalization, acronym boundaries, editable JSON/CSV round trip, glossary CLI, Word source and actual loopback HTTP route tests.
- Validated **330 unique entries across nine engineering domains** (69 semiconductor, 53 fabrication, 54 circuits, 36 signals, 30 communications, 22 each control, power, electromagnetics, measurement); no duplicate exact English term within a domain. Cross-domain homonyms are deliberately retained, not automatically conflated.
- Actual `stqa glossary search`, CSV/JSON export, custom CSV validation and glossary check succeeded. Synthetic PDF/DOCX comparison still produces 7 scientific token candidates, 4 layout flags, one scan candidate, plus 3 lexical term advisories independently. A Word-source comparison was generated as a second original synthetic example.
- Actual localhost HTTP endpoints tested: page load, term search, missing-token rejection, malformed upload rejection, PDF+DOCX and DOCX+DOCX upload/review responses, no translator claim. The server does not expose any external listener.
- JavaScript dashboard executed using controlled DOM doubles (numeric category/search and glossary filter smoke). No actual browser visual layout is claimed: the local Chromium executable was unavailable. No live public server, Microsoft Word automation, or hosted translation backend has been tested.
- Previous trace regression still passes: original 640×360 circuit, 21 closed contours, 942 vertices, one path; independent Inkscape foreground IoU=1.0 on the thresholded monochrome mask only.
- Original synthetic fixtures only, deterministic generator; no actual textbook or user document. Original v0.1.0 source/wheel are preserved separately.

Reproduce:
```bash
python -m pip install -e ".[dev]"
python scripts/make_fixtures.py
python -m unittest discover -s tests -v
stqa glossary validate
stqa glossary export --format csv --out out/glossary.csv
stqa glossary validate --glossary-file out/glossary.csv
stqa compare fixtures/source.docx fixtures/translation.docx --out out/word.json --html out/word.html
node scripts/check_report.mjs
```

No remote CI or scientific-translation accuracy benchmark has been run.

**Release packaging:** built the universal v0.2.0 wheel, installed it outside the source tree in a dedicated virtual environment using local dependencies, and exercised installed `stqa --version`, glossary validation/search, Word-source compare, batch and SVG trace with Inkscape. All 330 bundled glossary records loaded from the installed wheel. Installed trace IoU 1.0 relative to thresholded source mask.
