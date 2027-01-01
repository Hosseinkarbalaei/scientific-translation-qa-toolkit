"""Opt-in translation adapters with explicit data/cost disclosure.

No adapter in this package sends data anywhere. External adapters are a
future, separately approved step: the interface forces every adapter to
declare whether it sends data externally and what it costs, and
:func:`run_adapter` refuses external adapters unless the caller confirms
that disclosure was shown to the user.
"""
from __future__ import annotations

import re


class Adapter:
    name = "base"
    sends_data_externally = False
    cost_description = "free, runs locally"

    def disclosure(self) -> dict:
        return {
            "adapter": self.name,
            "sends_data_externally": self.sends_data_externally,
            "cost": self.cost_description,
            "data_sent": "segment source texts" if self.sends_data_externally else "nothing leaves this machine",
        }

    def translate(self, texts: list[str], source_language: str, target_language: str) -> list[str]:
        raise NotImplementedError


class ManualAdapter(Adapter):
    """Leaves segments for a human translator; the default, safest path."""

    name = "manual"

    def translate(self, texts, source_language, target_language):
        return ["" for _ in texts]


class GlossaryAdapter(Adapter):
    """Offline draft aid: substitutes known EN engineering terms with the
    preferred Persian term from the built-in term bank.

    This is deliberately partial. Untranslated prose stays in English so a
    human reviewer sees exactly what still needs work; the result is a
    draft, never a finished translation.
    """

    name = "glossary"
    cost_description = "free, offline term substitution only"

    def __init__(self, entries=None):
        if entries is None:
            from .glossary import load_glossary

            entries = load_glossary()
        pairs = []
        for entry in entries:
            if entry.get("preferred_fa"):
                pairs.append((entry["term_en"], entry["preferred_fa"][0]))
        # Longest terms first so multi-word terms win over their parts.
        self._pairs = sorted(pairs, key=lambda pair: -len(pair[0]))

    def translate(self, texts, source_language, target_language):
        if (source_language, target_language) != ("en", "fa"):
            raise ValueError("Glossary adapter currently supports en -> fa only.")
        out = []
        for text in texts:
            result = text
            for term_en, term_fa in self._pairs:
                result = re.sub(
                    r"(?i)(?<![A-Za-z])" + re.escape(term_en) + r"(?![A-Za-z])",
                    term_fa,
                    result,
                )
            out.append(result if result != text else "")
        return out


class FileAdapter(Adapter):
    """Imports human translations from a JSON mapping of segment ID to text."""

    name = "file"
    cost_description = "free, reads a local file you provide"

    def __init__(self, mapping: dict):
        if not isinstance(mapping, dict):
            raise ValueError("Translation file must be a JSON object mapping segment IDs to texts.")
        self._mapping = mapping
        self._ids: list[str] = []

    def translate_ids(self, ids: list[str]) -> list[str]:
        return [str(self._mapping.get(segment_id, "")) for segment_id in ids]


def get_adapter(name: str, file_mapping: dict | None = None) -> Adapter:
    if name == "manual":
        return ManualAdapter()
    if name == "glossary":
        return GlossaryAdapter()
    if name == "file":
        if file_mapping is None:
            raise ValueError("File adapter requires --file with a JSON mapping.")
        return FileAdapter(file_mapping)
    raise ValueError(f"Unknown adapter: {name}. Available: manual, glossary, file.")


def run_adapter(job: dict, adapter: Adapter, *, disclosure_confirmed: bool = False,
                only_pending: bool = True) -> dict:
    """Fill draft translations into a job, resumably.

    Segments that already have target text are kept when ``only_pending``
    is set, so an interrupted job can be resumed without losing human work.
    """
    disclosure = adapter.disclosure()
    if disclosure["sends_data_externally"] and not disclosure_confirmed:
        raise ValueError(
            "This adapter sends data externally; show the disclosure to the user "
            "and confirm before running it."
        )
    if job.get("kind") != "translation_job":
        raise ValueError("Expected a translation_job document.")

    targets = [
        segment for segment in job["segments"]
        if not (only_pending and segment.get("target_text", "").strip())
    ]
    if isinstance(adapter, FileAdapter):
        translations = adapter.translate_ids([segment["id"] for segment in targets])
    else:
        translations = adapter.translate(
            [segment["source_text"] for segment in targets],
            job.get("source_language", "en"),
            job.get("target_language", "fa"),
        )
    filled = 0
    for segment, translation in zip(targets, translations):
        if translation and translation.strip():
            segment["target_text"] = translation
            if segment.get("status") in (None, "pending"):
                segment["status"] = "draft"
            filled += 1

    translated = sum(1 for s in job["segments"] if s.get("target_text", "").strip())
    job.setdefault("adapter_history", []).append(
        {"adapter": adapter.name, "disclosure": disclosure, "filled_count": filled}
    )
    job["summary"] = {
        "segment_count": len(job["segments"]),
        "translated_count": translated,
        "coverage_percent": round(100.0 * translated / len(job["segments"]), 2) if job["segments"] else 100.0,
    }
    return {"disclosure": disclosure, "filled_count": filled, "summary": job["summary"]}
