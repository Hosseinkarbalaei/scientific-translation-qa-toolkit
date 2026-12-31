# Third-party components

The project distributes its own original source, synthetic fixtures and generated example reports. **No dependency wheels, external binaries, fonts or proprietary document artwork are bundled.** Dependencies are installed separately from their upstream distributions. Consult upstream licenses and bundled dependency notices.

| Component | Purpose | Upstream license |
|---|---|---|
| [pdfplumber](https://github.com/jsvine/pdfplumber) | PDF extraction | MIT |
| [pdfminer.six](https://github.com/pdfminer/pdfminer.six) | pdfplumber dependency | MIT |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | pdfplumber dependency | BSD-3-Clause / Apache-2.0 and PDFium notices |
| [python-docx](https://github.com/python-openxml/python-docx) | DOCX extraction/fixture | MIT |
| [lxml](https://lxml.de/) | XML dependency | BSD-3-Clause |
| [NumPy](https://numpy.org/) | geometry/masks | BSD-3-Clause and bundled dependency notices |
| [Pillow](https://python-pillow.org/) | images | MIT-CMU (HPND-style terms) |
| [ReportLab](https://www.reportlab.com/) | synthetic PDF fixture generation only | BSD-style |
| [Inkscape](https://inkscape.org/) | optional separately installed verification executable | GPL; never bundled, not imported/linked by the toolkit |
| [Node.js](https://nodejs.org/) | optional dashboard test runner | upstream licenses |

The independent pure-Python tracing implementation does not call or link Potrace, PyMuPDF, or other GPL/AGPL libraries. The toolkit's license is MIT; its users remain responsible for complying with each dependency's license and rights in their own source documents.
