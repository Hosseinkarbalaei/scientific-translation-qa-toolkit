"""Non-destructive extraction and structural audits for scientific translations.

Native extraction only: images and formulas are counted, not interpreted. No
external network or OCR is used. Block provenance points to input coordinates
or OOXML paragraph/table positions; it does not establish semantic equivalence.
"""
from pathlib import Path
from collections import Counter
import re
import zipfile

_ARABIC_RANGES = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]")
_MATH_HINT = re.compile(r"[=≈≠≤≥∑∫√±×÷∞∂∇]|[A-Za-z]_[A-Za-z0-9]|\b\d+\s*\^\s*[+−-]?\d+")
_MAX_UNCOMPRESSED = 512 * 1024 * 1024


def _arabic_letters(text):
    return sum(bool(_ARABIC_RANGES.fullmatch(c)) and c.isalpha() for c in text)


def _check_docx_archive(path):
    with zipfile.ZipFile(path) as archive:
        items = archive.infolist()
        if len(items) > 10000 or sum(x.file_size for x in items) > _MAX_UNCOMPRESSED:
            raise ValueError("DOCX archive exceeds extraction safety limit")
        if any(x.flag_bits & 1 for x in items):
            raise ValueError("Encrypted DOCX archive is unsupported")
        if "word/document.xml" not in archive.namelist():
            raise ValueError("DOCX is missing the main document part")


def _result(fmt, path):
    return {"format": fmt, "metadata": {"filename": Path(path).name},
            "blocks": [], "provenance": [], "audit": {}, "warnings": []}


def _add_block(result, text, **location):
    text = text.strip()
    if text:
        index = len(result["blocks"])
        result["blocks"].append(text)
        result["provenance"].append({"block_index": index, **location})


def read_pdf(path):
    """Return native text blocks and 1-based page/zero-based block provenance.

    PDF coordinates are top-left relative points in the page coordinate system.
    Scan candidates require manual OCR/visual comparison. The text order is
    geometric, not a guaranteed reconstruction of multi-column reading order.
    """
    import pdfplumber
    path = Path(path)
    out = _result("pdf", path)
    pages = []
    with pdfplumber.open(path) as pdf:
        out["metadata"].update(page_count=len(pdf.pages))
        for offset, page in enumerate(pdf.pages):
            page_no = offset + 1
            page_blocks = 0
            chars = 0
            hints = 0
            # Each geometric text line is a block. PDF does not store paragraphs
            # as semantic objects; grouping them could inadvertently merge columns.
            lines = page.extract_text_lines(layout=False, strip=True, return_chars=False)
            for native_index, line in enumerate(lines):
                raw = line.get("text", "")
                if not raw.strip():
                    continue
                bbox = [line["x0"], line["top"], line["x1"], line["bottom"]]
                chars += len(raw.strip())
                hints += int(bool(_MATH_HINT.search(raw)))
                page_blocks += 1
                _add_block(out, raw, page=page_no, native_block_index=native_index,
                           bbox=[round(float(x), 3) for x in bbox])
            image_info = page.images
            drawing_count = len(page.lines) + len(page.rects) + len(page.curves)
            # Image-only pages can be scans or legitimate full-page graphics.
            scanned_candidate = page_blocks == 0 and bool(image_info)
            sparse_text_with_images = 0 < chars < 80 and bool(image_info)
            if scanned_candidate:
                out["warnings"].append({"code": "pdf_image_only_page", "page": page_no,
                                        "message": "No native text; image-only page may require OCR."})
            elif sparse_text_with_images:
                out["warnings"].append({"code": "pdf_sparse_text_with_images", "page": page_no,
                                        "message": "Sparse native text with images; text may be incomplete."})
            elif not page_blocks:
                out["warnings"].append({"code": "pdf_no_native_text", "page": page_no,
                                        "message": "No visible native text extracted; check visually."})
            pages.append({"page": page_no, "text_blocks": page_blocks, "native_text_chars": chars,
                          "image_occurrences": len(image_info), "vector_drawings": drawing_count,
                          "image_only_scan_candidate": scanned_candidate,
                          "sparse_text_with_images": sparse_text_with_images,
                          "equation_like_text_blocks": hints,
                          "image_bboxes": [[round(float(x[k]), 3) for k in ("x0", "top", "x1", "bottom")]
                                            for x in image_info]})
    out["audit"].update(pages=pages, page_count=len(pages),
                        text_block_count=len(out["blocks"]),
                        image_occurrences=sum(p["image_occurrences"] for p in pages),
                        vector_drawings=sum(p["vector_drawings"] for p in pages),
                        equation_like_text_blocks=sum(p["equation_like_text_blocks"] for p in pages),
                        scan_candidate_pages=[p["page"] for p in pages if p["image_only_scan_candidate"]],
                        note="Native extraction only. Formula hints are heuristic; superscripts, fractions, "
                             "reading order, images and glyph mappings require visual verification.")
    return out


def _property(ppr, tag):
    """Return an OOXML paragraph property and distinguish absent from false."""
    from docx.oxml.ns import qn
    if ppr is None:
        return None
    el = ppr.find(qn("w:" + tag))
    if el is None:
        return None
    val = el.get(qn("w:val"))
    if tag == "bidi":
        return val is None or str(val).lower() not in {"0", "false", "off"}
    return val


def _effective_property(paragraph, doc, tag):
    """Resolve direct paragraph formatting, paragraph style chain, doc defaults.

    Table conditional styles, theme/layout, character run direction and field
    behavior are not fully evaluated. 'unspecified' means no declaration was
    found, not proof of Word's final rendered direction or alignment.
    """
    val = _property(paragraph._p.pPr, tag)
    if val is not None:
        return val, "direct"
    style = paragraph.style
    seen = set()
    while style is not None and style.style_id not in seen:
        seen.add(style.style_id)
        val = _property(style.element.pPr, tag)
        if val is not None:
            return val, "style:" + style.style_id
        style = style.base_style
    from docx.oxml.ns import qn
    defaults = doc.styles.element.find(qn("w:docDefaults"))
    default_ppr = None
    if defaults is not None:
        child = defaults.find(qn("w:pPrDefault"))
        if child is not None:
            default_ppr = child.find(qn("w:pPr"))
    val = _property(default_ppr, tag)
    if val is not None:
        return val, "document_defaults"
    return None, "unspecified"


def read_docx(path):
    """Extract body text and cell text in XML order; audit Persian RTL/justify.

    Paragraph/table provenance is 1-based and includes the direct child paths.
    Non-text content is counted, not interpreted. Repeated merged-cell aliases
    are not emitted repeatedly. No mutation, external relationships or macros.
    """
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    path = Path(path)
    _check_docx_archive(path)
    doc = Document(path)
    out = _result("docx", path)
    issues = []
    paragraphs = []
    totals = Counter()
    seen_cells = set()

    def visit_paragraph(paragraph, location):
        totals["paragraphs"] += 1
        text = paragraph.text
        math_nodes = paragraph._p.xpath(".//m:oMath")
        image_nodes = paragraph._p.xpath(".//w:drawing//a:blip")
        legacy_pictures = paragraph._p.xpath(".//w:pict")
        totals["omml_equations"] += len(math_nodes)
        totals["drawing_image_occurrences"] += len(image_nodes)
        totals["legacy_pictures"] += len(legacy_pictures)
        totals["paragraphs_with_math_hint"] += int(bool(_MATH_HINT.search(text)))
        arabic = _arabic_letters(text) > 0
        bidi, bidi_source = _effective_property(paragraph, doc, "bidi")
        alignment, alignment_source = _effective_property(paragraph, doc, "jc")
        item = {"location": location, "arabic_script_text": arabic,
                "rtl": bidi, "rtl_source": bidi_source,
                "alignment": alignment, "alignment_source": alignment_source,
                "image_occurrences": len(image_nodes), "legacy_picture_occurrences": len(legacy_pictures),
                "omml_equations": len(math_nodes)}
        paragraphs.append(item)
        if arabic:
            totals["arabic_script_paragraphs"] += 1
            if bidi is not True:
                issues.append({"code": "docx_rtl_not_declared", "location": location,
                               "observed": bidi, "source": bidi_source,
                               "message": "Arabic-script paragraph lacks confirmed RTL paragraph direction."})
            else:
                totals["arabic_script_rtl_confirmed"] += 1
            if alignment != "both":
                issues.append({"code": "docx_not_justified", "location": location,
                               "observed": alignment, "source": alignment_source,
                               "message": "Arabic-script paragraph lacks conventional full justification."})
            else:
                totals["arabic_script_justified"] += 1
        if text.strip():
            _add_block(out, text, location=location, rtl=bidi, alignment=alignment,
                       omml_equations=len(math_nodes), image_occurrences=len(image_nodes))

    def visit_table(table, prefix):
        totals["tables"] += 1
        for row_no, row in enumerate(table.rows, 1):
            for col_no, cell in enumerate(row.cells, 1):
                # Repeated aliases refer to the same underlying XML element.
                if cell._tc in seen_cells:
                    continue
                seen_cells.add(cell._tc)
                totals["unique_cells"] += 1
                cell_path = prefix + f"/row[{row_no}]/cell[{col_no}]"
                visit_container(cell, cell_path)

    def visit_container(container, prefix):
        paragraph_no = table_no = 0
        for item in container.iter_inner_content():
            if isinstance(item, Paragraph):
                paragraph_no += 1
                visit_paragraph(item, prefix + f"/paragraph[{paragraph_no}]")
            elif isinstance(item, Table):
                table_no += 1
                visit_table(item, prefix + f"/table[{table_no}]")

    visit_container(doc, "body")
    out["warnings"].extend(issues)
    # Content types that often escape paragraph extraction; report counts rather
    # than implying that they are covered. Header/footer text may be relevant.
    body = doc.element.body
    uncovered = {
        "textboxes": len(body.xpath(".//w:txbxContent")),
        "tracked_insertions": len(body.xpath(".//w:ins")),
        "tracked_deletions": len(body.xpath(".//w:del")),
        "content_controls": len(body.xpath(".//w:sdt")),
        "footnote_references": len(body.xpath(".//w:footnoteReference")),
        "endnote_references": len(body.xpath(".//w:endnoteReference")),
    }
    # Header/footer parts are not themselves traversed; report presence.
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    header_footer_parts = sum(rel.reltype in {RT.HEADER, RT.FOOTER} for rel in doc.part.rels.values())
    uncovered["header_footer_parts"] = header_footer_parts
    if any(uncovered.values()):
        out["warnings"].append({"code": "docx_additional_content_not_extracted", "counts": uncovered,
                                "message": "Additional OOXML structures are not fully traversed; verify manually."})
    out["metadata"].update(sections=len(doc.sections), body_text_block_count=len(out["blocks"]))
    out["audit"] = {"paragraphs": paragraphs, "paragraph_count": totals["paragraphs"],
                    "table_count": totals["tables"], "unique_table_cells": totals["unique_cells"],
                    "arabic_script_paragraphs": totals["arabic_script_paragraphs"],
                    "arabic_script_rtl_confirmed": totals["arabic_script_rtl_confirmed"],
                    "arabic_script_justified": totals["arabic_script_justified"],
                    "image_occurrences": totals["drawing_image_occurrences"],
                    "legacy_picture_occurrences": totals["legacy_pictures"],
                    "omml_equation_count": totals["omml_equations"],
                    "equation_like_text_paragraphs": totals["paragraphs_with_math_hint"],
                    "issues": issues, "additional_content": uncovered,
                    "note": "Body paragraphs and table cells only. Direct and inherited paragraph style "
                            "properties plus document defaults are resolved; table conditional formatting, "
                            "run bidi, fields and rendered pagination need visual verification. RTL/justify "
                            "flags are review candidates, not errors for titles or intentional captions. "
                            "OMML is counted only; equation semantics require manual review."}
    return out

