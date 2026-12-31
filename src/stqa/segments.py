"""Structured, non-destructive DOCX segmentation for translation workflows.

This is the first v0.3 slice: it inventories translatable paragraph/run text
with stable location-based IDs and records protected OOXML nodes (equations,
drawings, hyperlinks and fields) by hash. It never modifies the input and it
does not translate anything. IDs are stable for an unchanged document layout;
inserting or deleting earlier paragraphs or tables renumbers later locations,
so a translation job must pin the source hash recorded in the output.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from pathlib import Path

from .documents import _check_docx_archive

SCHEMA_VERSION = "1.0"

_PROTECTED_KINDS = {
    "oMath": "equation",
    "oMathPara": "equation_paragraph",
    "drawing": "drawing",
    "pict": "legacy_picture",
    "hyperlink": "hyperlink",
    "fldSimple": "field",
    "instrText": "field_instruction",
}


def _local_name(element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _xml_hash(element) -> str:
    from lxml import etree

    return hashlib.sha256(etree.tostring(element)).hexdigest()


def _run_text(run_element) -> str:
    return "".join(
        node.text or ""
        for node in run_element.iter()
        if _local_name(node) in {"t", "delText"}
    )


def _paragraph_segment(paragraph, location: str, protected: list[dict]) -> dict:
    runs = []
    placeholder_parts = []
    run_no = 0
    protected_no = 0

    def add_protected(element, kind: str) -> str:
        nonlocal protected_no
        protected_no += 1
        node_id = f"{location}/protected[{protected_no}]"
        protected.append(
            {
                "id": node_id,
                "kind": kind,
                "location": location,
                "xml_sha256": _xml_hash(element),
            }
        )
        return "{{protected:" + node_id + "}}"

    # Walk direct children in document order so placeholders stay where the
    # protected node appears relative to the surrounding prose.
    for child in paragraph._p:
        name = _local_name(child)
        if name == "r":
            run_no += 1
            text = _run_text(child)
            runs.append({"id": f"{location}/run[{run_no}]", "text": text})
            placeholder_parts.append(text)
            for node in child.iter():
                kind = _PROTECTED_KINDS.get(_local_name(node))
                if kind in {"drawing", "legacy_picture", "field_instruction"}:
                    placeholder_parts.append(add_protected(node, kind))
        elif name in _PROTECTED_KINDS:
            placeholder_parts.append(add_protected(child, _PROTECTED_KINDS[name]))
            if name == "hyperlink":
                # Link text is translatable prose, but the relationship and
                # target stay protected; expose the text after the marker.
                placeholder_parts.append(_run_text(child))

    return {
        "id": f"segment:{location}",
        "location": location,
        "text": paragraph.text,
        "placeholder_text": "".join(placeholder_parts),
        "runs": runs,
        "protected_ids": [item["id"] for item in protected if item["location"] == location],
    }


def segment_docx(path) -> dict:
    """Return stable paragraph/run segments and a protected-node inventory.

    Body paragraphs and table cells are traversed in XML order, matching
    :func:`stqa.documents.read_docx`. Headers, footers, text boxes, notes and
    tracked changes are reported as uncovered instead of being silently
    treated as translated content.
    """
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    path = Path(path)
    _check_docx_archive(path)
    source_bytes = path.read_bytes()
    doc = Document(path)
    segments: list[dict] = []
    protected: list[dict] = []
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
                if item.text.strip() or item._p.xpath(".//m:oMath | .//w:drawing | .//w:pict"):
                    segments.append(_paragraph_segment(item, location, protected))
            elif isinstance(item, Table):
                table_no += 1
                visit_table(item, prefix + f"/table[{table_no}]")

    visit_container(doc, "body")

    body = doc.element.body
    uncovered = {
        "textboxes": len(body.xpath(".//w:txbxContent")),
        "tracked_insertions": len(body.xpath(".//w:ins")),
        "tracked_deletions": len(body.xpath(".//w:del")),
        "content_controls": len(body.xpath(".//w:sdt")),
        "footnote_references": len(body.xpath(".//w:footnoteReference")),
        "endnote_references": len(body.xpath(".//w:endnoteReference")),
    }
    warnings = []
    if any(uncovered.values()):
        warnings.append(
            {
                "code": "docx_additional_content_not_segmented",
                "counts": uncovered,
                "message": "Additional OOXML structures are inventoried as uncovered, not segmented.",
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "docx_segments",
        "source": {
            "filename": path.name,
            "sha256": hashlib.sha256(source_bytes).hexdigest(),
            "size_bytes": len(source_bytes),
        },
        "segments": segments,
        "protected_inventory": protected,
        "summary": {
            "segment_count": len(segments),
            "run_count": sum(len(segment["runs"]) for segment in segments),
            "protected_count": len(protected),
            "protected_by_kind": dict(sorted(Counter(item["kind"] for item in protected).items())),
        },
        "warnings": warnings,
        "note": (
            "Segmentation only: no translation was performed and the input was not modified. "
            "Pin translations to the source SHA-256; location IDs can renumber if the "
            "document structure changes."
        ),
    }
