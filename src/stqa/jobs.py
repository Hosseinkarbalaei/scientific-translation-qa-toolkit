"""Editable translation jobs built from DOCX segments.

A job is the human-reviewable bridge between segmentation and a translated
document: every segment keeps its stable ID, source text with protected-node
placeholders, an empty target field and a review status. Validation checks
the invariants a translator must not break silently — protected placeholders
and numeric values — without claiming the translation itself is correct.
"""
from __future__ import annotations

import re
from collections import Counter

SCHEMA_VERSION = "1.0"
_PLACEHOLDER = re.compile(r"\{\{protected:[^}]+\}\}")
_NUMBER = re.compile(r"[+-]?(?:\d+(?:[.,]\d+)?|\.\d+)(?:[eE][+-]?\d+)?")
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_STATUSES = {"pending", "draft", "reviewed", "approved"}


def create_job(segment_result: dict, source_language: str = "en", target_language: str = "fa") -> dict:
    """Create an editable translation job from ``segment_docx`` output."""
    if segment_result.get("kind") != "docx_segments":
        raise ValueError("Expected a docx_segments document from `stqa segment`.")
    segments = [
        {
            "id": segment["id"],
            "location": segment["location"],
            "source_text": segment["placeholder_text"],
            "target_text": "",
            "status": "pending",
            "protected_ids": list(segment["protected_ids"]),
        }
        for segment in segment_result["segments"]
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "translation_job",
        "source": dict(segment_result["source"]),
        "source_language": source_language,
        "target_language": target_language,
        "segments": segments,
        "summary": {"segment_count": len(segments), "translated_count": 0, "coverage_percent": 0.0},
        "note": (
            "Fill target_text per segment and keep every {{protected:...}} placeholder "
            "exactly once. Do not change numeric values; validation flags differences "
            "for human review instead of correcting them."
        ),
    }


def _numbers(text: str) -> Counter:
    normalized = text.translate(_DIGITS).replace("٫", ".").replace("٬", "")
    values = []
    for match in _NUMBER.finditer(normalized):
        token = match.group(0).replace(",", ".")
        try:
            values.append(repr(float(token)))
        except ValueError:
            values.append(token)
    return Counter(values)


def validate_job(job: dict) -> dict:
    """Validate structure, placeholders and numeric preservation in a job."""
    if job.get("kind") != "translation_job":
        raise ValueError("Expected a translation_job document.")
    segments = job.get("segments")
    if not isinstance(segments, list):
        raise ValueError("Translation job must contain a segments array.")

    errors, warnings = [], []
    seen_ids = set()
    translated = 0
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            errors.append({"code": "segment_not_object", "index": index})
            continue
        segment_id = segment.get("id")
        if not isinstance(segment_id, str) or not segment_id:
            errors.append({"code": "segment_missing_id", "index": index})
            continue
        if segment_id in seen_ids:
            errors.append({"code": "duplicate_segment_id", "segment_id": segment_id})
        seen_ids.add(segment_id)

        status = segment.get("status", "pending")
        if status not in _STATUSES:
            errors.append({"code": "invalid_status", "segment_id": segment_id, "status": status})

        source_text = segment.get("source_text", "")
        target_text = segment.get("target_text", "")
        if not isinstance(source_text, str) or not isinstance(target_text, str):
            errors.append({"code": "segment_text_not_string", "segment_id": segment_id})
            continue
        if not target_text.strip():
            if status in {"reviewed", "approved"}:
                errors.append({"code": "empty_target_marked_complete", "segment_id": segment_id, "status": status})
            continue
        translated += 1

        source_placeholders = Counter(_PLACEHOLDER.findall(source_text))
        target_placeholders = Counter(_PLACEHOLDER.findall(target_text))
        if source_placeholders != target_placeholders:
            errors.append(
                {
                    "code": "protected_placeholder_mismatch",
                    "segment_id": segment_id,
                    "missing": sorted((source_placeholders - target_placeholders).elements()),
                    "unexpected": sorted((target_placeholders - source_placeholders).elements()),
                }
            )

        source_numbers = _numbers(_PLACEHOLDER.sub(" ", source_text))
        target_numbers = _numbers(_PLACEHOLDER.sub(" ", target_text))
        if source_numbers != target_numbers:
            warnings.append(
                {
                    "code": "numeric_values_changed",
                    "segment_id": segment_id,
                    "missing": sorted((source_numbers - target_numbers).elements()),
                    "unexpected": sorted((target_numbers - source_numbers).elements()),
                    "message": "Numeric values differ; a human must confirm this is intentional.",
                }
            )

    total = len(segments)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "translation_job_validation",
        "valid": not errors,
        "summary": {
            "segment_count": total,
            "translated_count": translated,
            "pending_count": total - translated,
            "coverage_percent": round(100.0 * translated / total, 2) if total else 100.0,
            "error_count": len(errors),
            "warning_count": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
        "note": "Structural validation only; it does not establish translation accuracy.",
    }
