"""Figures, colour themes and book covers for translated documents.

Design rules:
- Original figures are never deleted. A vectorised SVG copy is embedded
  next to the original drawing (Word ``asvg:svgBlip``) and also written to
  a figures folder with an inventory, so nothing is lost if a reader does
  not support SVG-in-DOCX.
- Colour themes only recolour headings, equations and note paragraphs;
  body text keeps a high-contrast colour for readability.
- Covers are generated locally as a DOCX first page plus a standalone SVG.
"""
from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

THEMES = {
    "none": None,
    "ocean": {"heading": "0B4F6C", "equation": "0B4F6C", "accent": "01BAEF",
              "note_highlight": "cyan", "body": "1A1A2E"},
    "sunset": {"heading": "8C2D39", "equation": "8C2D39", "accent": "F4A259",
               "note_highlight": "yellow", "body": "2B2118"},
    "forest": {"heading": "1B4332", "equation": "1B4332", "accent": "74C69D",
               "note_highlight": "green", "body": "14231C"},
    "royal": {"heading": "3A0CA3", "equation": "3A0CA3", "accent": "F72585",
              "note_highlight": "magenta", "body": "1B1B2F"},
}

_RASTER = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff"}


def extract_figures(docx_path, out_dir) -> list[dict]:
    """Extract embedded figures and vectorise raster line art to SVG."""
    from .trace import trace_image

    docx_path, out_dir = Path(docx_path), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    figures = []
    with zipfile.ZipFile(docx_path) as archive:
        names = [n for n in archive.namelist()
                 if n.startswith("word/media/") and not n.endswith("/")]
        for index, name in enumerate(sorted(names), 1):
            data = archive.read(name)
            suffix = Path(name).suffix.lower()
            target = out_dir / f"figure-{index}{suffix}"
            target.write_bytes(data)
            entry = {
                "index": index,
                "part": name,
                "file": target.name,
                "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "svg_file": None,
                "trace": None,
            }
            if suffix in _RASTER:
                svg_path = out_dir / f"figure-{index}.svg"
                try:
                    metrics = trace_image(target, svg_path)
                    entry["svg_file"] = svg_path.name
                    entry["trace"] = {k: metrics.get(k) for k in
                                      ("paths", "points", "coverage", "iou")
                                      if k in metrics}
                except Exception as exc:  # keep the original, report the failure
                    entry["trace"] = {"error": type(exc).__name__}
            figures.append(entry)
    return figures


def embed_svg(doc, paragraph, svg_bytes: bytes, *, width_emu: int = 4_572_000) -> None:
    """Embed an SVG drawing at the end of ``paragraph`` (Word svgBlip)."""
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from lxml import etree

    package = doc.part.package
    existing = {str(part.partname) for part in package.iter_parts()}
    number = 1
    while f"/word/media/vector{number}.svg" in existing:
        number += 1
    part = Part(PackURI(f"/word/media/vector{number}.svg"),
                "image/svg+xml", svg_bytes, package)
    package.rels.get_or_add(RT.IMAGE, part)
    r_id = doc.part.relate_to(part, RT.IMAGE)

    height_emu = int(width_emu * 0.75)
    drawing_xml = f"""
    <w:drawing xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
               xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
               xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
               xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
               xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
               xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main">
      <wp:inline distT="0" distB="0" distL="0" distR="0">
        <wp:extent cx="{width_emu}" cy="{height_emu}"/>
        <wp:docPr id="{9000 + number}" name="Vector figure {number}"/>
        <a:graphic>
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic>
              <pic:nvPicPr><pic:cNvPr id="{9000 + number}" name="vector{number}.svg"/>
                <pic:cNvPicPr/></pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="{r_id}">
                  <a:extLst><a:ext uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">
                    <asvg:svgBlip r:embed="{r_id}"/>
                  </a:ext></a:extLst>
                </a:blip>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr><a:xfrm><a:off x="0" y="0"/>
                <a:ext cx="{width_emu}" cy="{height_emu}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>"""
    run = OxmlElement("w:r")
    run.append(etree.fromstring(drawing_xml))
    paragraph._p.append(run)


def _set_run_color(run_element, color: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    r_pr = run_element.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        run_element.insert(0, r_pr)
    existing = r_pr.find(qn("w:color"))
    if existing is not None:
        r_pr.remove(existing)
    color_el = OxmlElement("w:color")
    color_el.set(qn("w:val"), color)
    r_pr.append(color_el)


def apply_theme(doc, theme_name: str) -> dict:
    """Recolour headings, equations and note paragraphs with a theme."""
    from docx.oxml.ns import qn

    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme: {theme_name}")
    theme = THEMES[theme_name]
    counts = {"headings": 0, "equations": 0, "notes": 0}
    if theme is None:
        return counts
    for paragraph in doc.paragraphs:
        style = (paragraph.style.name or "").lower() if paragraph.style else ""
        is_heading = style.startswith("heading") or style.startswith("title")
        is_note = paragraph.text.strip().startswith(("نکته", "Note", "توجه"))
        for run in paragraph._p.iter(qn("w:r")):
            if is_heading:
                _set_run_color(run, theme["heading"])
            elif is_note:
                from docx.oxml import OxmlElement
                r_pr = run.find(qn("w:rPr"))
                if r_pr is None:
                    r_pr = OxmlElement("w:rPr")
                    run.insert(0, r_pr)
                highlight = OxmlElement("w:highlight")
                highlight.set(qn("w:val"), theme["note_highlight"])
                r_pr.append(highlight)
        if is_heading:
            counts["headings"] += 1
        if is_note:
            counts["notes"] += 1
        for math_run in paragraph._p.iter(qn("m:r")):
            _set_run_color(math_run, theme["equation"])
            counts["equations"] += 1
    # Tables too: equations and notes inside cells.
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for math_run in paragraph._p.iter(qn("m:r")):
                        _set_run_color(math_run, theme["equation"])
                        counts["equations"] += 1
    return counts


def cover_svg(title: str, author: str = "", subject: str = "",
              theme_name: str = "ocean") -> str:
    """A clean engineering book cover as standalone SVG."""
    theme = THEMES.get(theme_name) or THEMES["ocean"]
    def esc(text: str) -> str:
        return (text.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1131" viewBox="0 0 800 1131">
  <rect width="800" height="1131" fill="#{theme['heading']}"/>
  <rect x="0" y="880" width="800" height="14" fill="#{theme['accent']}"/>
  <circle cx="650" cy="220" r="150" fill="none" stroke="#{theme['accent']}" stroke-width="3" opacity="0.7"/>
  <circle cx="650" cy="220" r="95" fill="none" stroke="#ffffff" stroke-width="2" opacity="0.5"/>
  <path d="M120 760 Q 260 620 400 760 T 680 760" fill="none" stroke="#{theme['accent']}" stroke-width="5"/>
  <text x="400" y="430" text-anchor="middle" font-family="Tahoma, Arial, sans-serif"
        font-size="54" font-weight="bold" fill="#ffffff" direction="rtl">{esc(title)}</text>
  <text x="400" y="510" text-anchor="middle" font-family="Tahoma, Arial, sans-serif"
        font-size="30" fill="#{theme['accent']}" direction="rtl">{esc(subject)}</text>
  <text x="400" y="1010" text-anchor="middle" font-family="Tahoma, Arial, sans-serif"
        font-size="34" fill="#ffffff" direction="rtl">{esc(author)}</text>
</svg>
"""


def add_cover_page(doc, title: str, author: str = "", subject: str = "",
                   theme_name: str = "ocean") -> None:
    """Insert a Persian cover page at the start of the document."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    theme = THEMES.get(theme_name) or THEMES["ocean"]
    body = doc.element.body
    anchor = body[0] if len(body) else None

    def make_paragraph(text, size, color, bold=False, space_before=0):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_pr = paragraph._p.get_or_add_pPr()
        p_pr.append(OxmlElement("w:bidi"))
        if space_before:
            paragraph.paragraph_format.space_before = Pt(space_before)
        run = paragraph.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
        run.font.color.rgb = RGBColor.from_string(color)
        if anchor is not None:
            anchor.addprevious(paragraph._p)
        return paragraph

    make_paragraph(title, 30, theme["heading"], bold=True, space_before=180)
    if subject:
        make_paragraph(subject, 16, theme["accent"], space_before=24)
    if author:
        make_paragraph(author, 18, theme["body"], space_before=120)
    break_paragraph = doc.add_paragraph()
    run = break_paragraph.add_run()
    run.add_break(docx_break())
    if anchor is not None:
        anchor.addprevious(break_paragraph._p)


def docx_break():
    from docx.enum.text import WD_BREAK

    return WD_BREAK.PAGE
