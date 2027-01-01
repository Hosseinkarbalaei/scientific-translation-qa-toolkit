"""Apply reviewed translation jobs back into a new DOCX.

The source document is never modified. Protected OOXML nodes (equations,
drawings, hyperlinks and fields) are copied from the original paragraph into
the translated paragraph at the placeholder positions, so their XML survives
byte-for-byte at the element level. Segments without a target text are left
unchanged and reported as skipped.
"""
from __future__ import annotations

import copy
import hashlib
import re
from pathlib import Path

from .documents import _check_docx_archive
from .equations import EquationError, build_equation, persian_digits, persian_typography, split_math
from .jobs import validate_job
from .segments import _PROTECTED_KINDS, _local_name, segment_docx

_PLACEHOLDER = re.compile(r"\{\{protected:([^}]+)\}\}")
_LABEL = re.compile(r"\{#eq:([A-Za-z0-9_-]+)\}")
_EQREF = re.compile(r"\\eqref\{([A-Za-z0-9_-]+)\}")
_DISPLAY = re.compile(r"\$\$.+?\$\$", re.DOTALL)


def _equation_labels(job: dict) -> dict:
    """Map display-equation labels to their numbers, in document order."""
    labels, counter = {}, 0
    for segment in job.get("segments", []):
        text = segment.get("target_text", "")
        events = [(m.start(), "display", None) for m in _DISPLAY.finditer(text)]
        events += [(m.start(), "label", m.group(1)) for m in _LABEL.finditer(text)]
        for _, kind, name in sorted(events):
            if kind == "display":
                counter += 1
            elif counter:
                labels[name] = counter
    return labels
_ARABIC = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]")


def _protected_elements(paragraph, location: str) -> dict:
    """Map placeholder IDs to original elements, mirroring segmentation order."""
    found = {}
    counter = 0
    for child in paragraph._p:
        name = _local_name(child)
        if name == "r":
            for node in child.iter():
                kind = _PROTECTED_KINDS.get(_local_name(node))
                if kind in {"drawing", "legacy_picture", "field_instruction"}:
                    counter += 1
                    found[f"{location}/protected[{counter}]"] = node
        elif name in _PROTECTED_KINDS:
            counter += 1
            found[f"{location}/protected[{counter}]"] = child
    return found


def _set_rtl(paragraph) -> None:
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    p_pr = paragraph._p.get_or_add_pPr()
    if p_pr.find(qn("w:bidi")) is None:
        p_pr.append(OxmlElement("w:bidi"))
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def _rewrite_paragraph(paragraph, location: str, target_text: str, *, equation_digits: str = "fa",
                       use_persian_digits: bool = True, stats: dict | None = None) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    protected = _protected_elements(paragraph, location)
    first_run = next((child for child in paragraph._p if _local_name(child) == "r"), None)
    run_properties = None
    if first_run is not None:
        r_pr = first_run.find(qn("w:rPr"))
        if r_pr is not None:
            run_properties = copy.deepcopy(r_pr)

    for child in list(paragraph._p):
        if _local_name(child) != "pPr":
            paragraph._p.remove(child)

    def add_plain(text: str) -> None:
        if not text:
            return
        text = persian_typography(text)
        if use_persian_digits:
            text = persian_digits(text)
        run = OxmlElement("w:r")
        if run_properties is not None:
            run.append(copy.deepcopy(run_properties))
        node = OxmlElement("w:t")
        node.set(qn("xml:space"), "preserve")
        node.text = text
        run.append(node)
        paragraph._p.append(run)

    def add_text(text: str) -> None:
        if stats is not None:
            def resolve_ref(match):
                number = stats["labels"].get(match.group(1))
                if number is None:
                    stats["equation_warnings"].append(
                        {"location": location, "formula": match.group(0),
                         "message": f"Unknown equation label: {match.group(1)}"})
                    return "(؟)"
                return f"({number})"
            text = _EQREF.sub(resolve_ref, text)
        text = _LABEL.sub("", text)
        for kind, chunk in split_math(text):
            if kind == "text":
                add_plain(chunk)
                continue
            try:
                paragraph._p.append(build_equation(chunk, digits=equation_digits,
                                                   display=kind == "display"))
                if stats is not None:
                    stats["equations_created"] += 1
                    stats["equations"].append({"location": location, "kind": kind,
                                               "formula": chunk, "status": "converted"})
                    if kind == "display":
                        stats["display_counter"] += 1
                        number = stats["display_counter"]
                        add_plain(f" ({number})")
            except EquationError as exc:
                # A malformed formula must not break the document.
                if stats is not None:
                    stats["equation_warnings"].append(
                        {"location": location, "formula": chunk, "message": str(exc)})
                    stats["equations"].append({"location": location, "kind": kind,
                                               "formula": chunk, "status": "fallback",
                                               "message": str(exc)})
                add_plain(chunk)

    position = 0
    for match in _PLACEHOLDER.finditer(target_text):
        add_text(target_text[position:match.start()])
        element = protected.get(match.group(1))
        if element is None:
            raise ValueError(f"Unknown protected placeholder: {match.group(1)}")
        clone = copy.deepcopy(element)
        if _local_name(clone) in {"drawing", "pict", "instrText"}:
            run = OxmlElement("w:r")
            if run_properties is not None:
                run.append(copy.deepcopy(run_properties))
            run.append(clone)
            paragraph._p.append(run)
        else:
            paragraph._p.append(clone)
        position = match.end()
    add_text(target_text[position:])

    if _ARABIC.search(target_text):
        _set_rtl(paragraph)


def apply_job(source_path, job: dict, out_path, *, equation_digits: str = "fa",
              use_persian_digits: bool = True, theme: str = "none",
              cover_title: str | None = None, cover_author: str = "",
              cover_subject: str = "", vectorize_figures: bool = False,
              figures_dir=None) -> dict:
    """Write a translated copy of ``source_path`` using a validated job."""
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    source_path, out_path = Path(source_path), Path(out_path)
    if source_path.resolve() == out_path.resolve():
        raise ValueError("Refusing to overwrite the source document.")
    _check_docx_archive(source_path)
    source_bytes = source_path.read_bytes()
    source_sha = hashlib.sha256(source_bytes).hexdigest()
    if job.get("source", {}).get("sha256") != source_sha:
        raise ValueError("Translation job was created for a different source document (SHA-256 mismatch).")

    validation = validate_job(job)
    if not validation["valid"]:
        raise ValueError(f"Translation job is invalid: {validation['summary']['error_count']} error(s).")

    current = segment_docx(source_path)
    current_ids = {segment["id"] for segment in current["segments"]}
    job_segments = {segment["id"]: segment for segment in job["segments"]}
    unknown = sorted(set(job_segments) - current_ids)
    if unknown:
        raise ValueError(f"Job contains segments not present in the source: {unknown}")

    doc = Document(source_path)
    applied, skipped = [], []
    stats = {"equations_created": 0, "equation_warnings": [], "equations": [],
             "display_counter": 0, "labels": _equation_labels(job)}
    seen_cells: set = set()

    def visit_table(table, prefix: str) -> None:
        for row_no, row in enumerate(table.rows, 1):
            for col_no, cell in enumerate(row.cells, 1):
                if cell._tc in seen_cells:
                    continue
                seen_cells.add(cell._tc)
                visit_container(cell, prefix + f"/row[{row_no}]/cell[{col_no}]")

    def visit_container(container, prefix: str) -> None:
        paragraph_no = table_no = 0
        for item in container.iter_inner_content():
            if isinstance(item, Paragraph):
                paragraph_no += 1
                location = prefix + f"/paragraph[{paragraph_no}]"
                segment = job_segments.get(f"segment:{location}")
                if segment is None:
                    continue
                if segment.get("target_text", "").strip():
                    _rewrite_paragraph(item, location, segment["target_text"],
                                       equation_digits=equation_digits,
                                       use_persian_digits=use_persian_digits, stats=stats)
                    applied.append(segment["id"])
                else:
                    skipped.append(segment["id"])
            elif isinstance(item, Table):
                table_no += 1
                visit_table(item, prefix + f"/table[{table_no}]")

    visit_container(doc, "body")

    graphics_report = {"theme": theme, "theme_counts": None, "cover": bool(cover_title),
                       "figures": []}
    if vectorize_figures:
        from .graphics import embed_svg, extract_figures
        figures_out = Path(figures_dir) if figures_dir else out_path.parent / (out_path.stem + "-figures")
        figures = extract_figures(source_path, figures_out)
        # Embed each vector copy in the paragraph that holds an original
        # drawing, keeping the original figure untouched.
        drawing_paragraphs = [p for p in doc.paragraphs
                              if p._p.xpath(".//w:drawing | .//w:pict")]
        svg_figures = [f for f in figures if f["svg_file"]]
        for figure, paragraph in zip(svg_figures, drawing_paragraphs):
            embed_svg(doc, paragraph, (figures_out / figure["svg_file"]).read_bytes())
            figure["embedded_in"] = "paragraph with original figure"
        graphics_report["figures"] = figures
        graphics_report["figures_dir"] = str(figures_out)
    if theme != "none":
        from .graphics import apply_theme
        graphics_report["theme_counts"] = apply_theme(doc, theme)
    if cover_title:
        from .graphics import add_cover_page, cover_svg
        add_cover_page(doc, cover_title, cover_author, cover_subject,
                       theme if theme != "none" else "ocean")
        cover_path = out_path.parent / (out_path.stem + "-cover.svg")
        cover_path.parent.mkdir(parents=True, exist_ok=True)
        cover_path.write_text(cover_svg(cover_title, cover_author, cover_subject,
                                        theme if theme != "none" else "ocean"),
                              encoding="utf-8")
        graphics_report["cover_svg"] = str(cover_path)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return {
        "schema_version": "1.0",
        "kind": "translation_apply_report",
        "source_sha256": source_sha,
        "output_filename": out_path.name,
        "applied_segment_ids": applied,
        "skipped_segment_ids": skipped,
        "summary": {"applied_count": len(applied), "skipped_count": len(skipped),
                    "equations_created": stats["equations_created"],
                    "equation_warning_count": len(stats["equation_warnings"])},
        "equation_warnings": stats["equation_warnings"],
        "equations": stats["equations"],
        "equation_labels": stats["labels"],
        "validation": validation["summary"],
        "graphics": graphics_report,
        "note": "Protected nodes were copied from the source; translation accuracy remains a human judgement.",
    }
