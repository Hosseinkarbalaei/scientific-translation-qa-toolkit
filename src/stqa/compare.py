"""Conservative, language-independent scientific translation triage.

The comparator inventories machine-readable tokens, not meaning. It neither
aligns translated paragraphs semantically nor establishes equation equivalence.
Its findings are review candidates, not proof of an omission or error.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import re
from typing import Any

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉₋₊", "0123456789-+")
_SUPERSCRIPT = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
_NUMBER = re.compile(
    r"(?<![\w.])(?P<sign>[+-]?)"
    r"(?P<mant>(?:[0-9]{1,3}(?:[,\u066c][0-9]{3})+|[0-9]+)(?:\.[0-9]+)?|\.[0-9]+)"
    r"(?:(?:[eE](?P<exp_e>[+-]?[0-9]+))"
    r"|(?:\s*[×·xX*]\s*10(?:\s*\^\s*(?P<exp_pow>[+-]?[0-9]+)"
    r"|(?P<exp_super>[" + _SUPERSCRIPT + r"]+))))?"
    r"(?![\d.,\u066c])"
)
# Case matters: mW, MW, mA, MA are not interchangeable. Only explicitly
# supported spellings are considered. Unknown unit strings remain unverified.
_UNIT_ATOM = (
    r"(?:Ω|Ohm|ohm|Pa|Hz|V|A|F|W|J|N|C|S|T|H|K|s|m|g|"
    r"eV|rad|mol|L|l|bar|atm|bit|byte|B)"
)
_PREFIX = r"(?:da|[yzafpnumcdhkMGTPEZYµμ])?"
_POWER = r"(?:\s*\^\s*[+-]?\d+|[" + _SUPERSCRIPT + r"]+)?"
_UNIT_TERM = rf"{_PREFIX}{_UNIT_ATOM}{_POWER}"
_UNIT = re.compile(
    rf"\s*(?P<unit>(?:%|°[CF]|{_UNIT_TERM}(?:\s*[/·⋅]\s*{_UNIT_TERM})*))"
    r"(?![\w°])"
)
# A decimal comma can be a thousands separator or a decimal marker, while
# Arabic U+066C is explicitly a thousands separator. Do not assume ASCII
# comma means either if the token has exactly three trailing digits.
_COMMA_CANDIDATE = re.compile(r"(?<!\w)[+-]?\d+,\d+(?!\d)")
_ID_CONTEXT = re.compile(
    r"(?:\b(?:figure|fig\.?|table|eq\.?|equation|section|chapter|page|ref\.?)"
    r"|شکل|جدول|رابطه|معادله|بخش|فصل|صفحه|ارجاع)\s*\(?\s*$",
    re.IGNORECASE,
)
_RELATIONS = re.compile(r"[=≈≃≅≠≤≥<>]")
_MATH_OPERATORS = re.compile(r"(?:[=≈≃≅≠≤≥<>+*/×·÷−-]|\^)")
_MATH_CHARACTERS = re.compile(
    r"^[\s\w\d.,()\[\]{}=≈≃≅≠≤≥<>+*/×·÷^−-]+$", re.UNICODE
)
_LATIN = re.compile(r"[A-Za-zΑ-Ωα-ω]")
_ARABIC = re.compile(r"[\u0600-\u06ff]")


def normalize_text(text: str) -> str:
    """Normalize only notation variants that are unambiguous in isolation."""
    return (
        text.translate(_DIGITS)
        .replace("\u066b", ".")  # Arabic decimal separator
        .replace("−", "-")
        .replace("﹣", "-")
        .replace("－", "-")
        .replace("\u200e", "")
        .replace("\u200f", "")
        .replace("\u061c", "")
        .replace("\u2066", "")
        .replace("\u2067", "")
        .replace("\u2068", "")
        .replace("\u2069", "")
    )


def _canonical_decimal(value: Decimal) -> str:
    if value.is_zero():
        return "0"
    # Decimal.normalize() observes context precision and can silently round.
    # Work directly from the exact tuple rather than risk a false match.
    t = value.as_tuple()
    digits, exponent = list(t.digits), t.exponent
    while len(digits) > 1 and digits[-1] == 0:
        digits.pop()
        exponent += 1
    return ("-" if t.sign else "") + "".join(map(str, digits)) + "e" + str(exponent)


def _unit_key(token: str) -> str:
    token = token.replace("μ", "µ").replace("Ohm", "Ω").replace("ohm", "Ω").replace("⋅", "·")
    token = re.sub(r"[" + _SUPERSCRIPT + r"]+", lambda m: "^" + m.group().translate(_SUPER), token)
    return re.sub(r"\s+", "", token)


def _numeric_inventory(blocks: list[str]) -> tuple[list[dict], list[dict]]:
    found: list[dict] = []
    ambiguous: list[dict] = []
    for i, original in enumerate(blocks):
        text = normalize_text(original)
        # Standalone ASCII comma sequences are inherently ambiguous. Inventory
        # separately and avoid silently pairing them with a different decimal.
        ambiguous_spans = []
        for m in _COMMA_CANDIDATE.finditer(text):
            ambiguous_spans.append(m.span())
            ambiguous.append({"block": i, "token": m.group(), "reason": "ascii_comma_ambiguous"})
        consumed_until = 0
        for m in _NUMBER.finditer(text):
            if m.start() < consumed_until:
                continue
            # A caret-associated exponent is equation notation, not an
            # independent measured literal. Powers of ten and unit powers
            # are consumed together by their preceding token.
            if re.search(r"\^\s*[+-]?$", text[max(0, m.start()-12):m.start()]):
                continue
            if any(m.start() < b and a < m.end() for a, b in ambiguous_spans):
                continue
            # Individual superscript digits in footnotes or formula variables
            # are not parsed as a scientific numeric literal.
            mant = m["mant"].replace("٬", "")
            exponent = m["exp_e"] or m["exp_pow"] or (m["exp_super"] or "").translate(_SUPER) or "0"
            end = m.end()
            # An unadorned power of ten is common scientific notation.
            # Other bases are not evaluated or normalized as numeric literals.
            if mant == "10" and exponent == "0":
                power = re.match(r"(?:\^\s*([+-]?\d+)|([" + _SUPERSCRIPT + r"]+))", text[end:])
                if power:
                    exponent = power.group(1) or power.group(2).translate(_SUPER)
                    mant = "1"
                    end += power.end()
            try:
                exp_int = int(exponent)
                # Bound malformed or very large exponents without expanding.
                if abs(exp_int) > 100_000:
                    raise ValueError
                value = Decimal(m["sign"] + mant + "e" + str(exp_int))
            except (InvalidOperation, ValueError):
                ambiguous.append({"block": i, "token": m.group(), "reason": "unparsed_number"})
                continue
            unit_m = _UNIT.match(text, end)
            unit = _unit_key(unit_m["unit"]) if unit_m else None
            role = "reference_candidate" if _ID_CONTEXT.search(text[max(0, m.start()-24):m.start()]) else "numeric_literal"
            consumed_until = unit_m.end() if unit_m else end
            found.append({
                "block": i, "token": text[m.start():consumed_until],
                "number": _canonical_decimal(value), "unit": unit, "role": role
            })
    return found, ambiguous


def _equation_inventory(blocks: list[str]) -> list[dict]:
    """Identify equation-looking lines or inline parenthesized expressions.

    Comparisons are literal normalized token strings only; never CAS or a
    mathematical equivalence test. Mixed-language/complex multiline equations
    may be missed and should be examined manually.
    """
    result: list[dict] = []
    for i, original in enumerate(blocks):
        text = normalize_text(original)
        for line in text.splitlines():
            candidates = []
            if _RELATIONS.search(line):
                if not _ARABIC.search(line) and _MATH_CHARACTERS.fullmatch(line):
                    candidates.append(line)
                else:
                    candidates.extend(m.group(1) for m in re.finditer(r"\(([^()]{1,200})\)", line)
                                      if _RELATIONS.search(m.group(1)))
            for candidate in candidates:
                candidate = candidate.strip()
                if not (_LATIN.search(candidate) and _RELATIONS.search(candidate)):
                    continue
                canonical = re.sub(r"[" + _SUPERSCRIPT + r"]+", lambda m: "^" + m.group().translate(_SUPER), candidate)
                canonical = re.sub(r"[₀₁₂₃₄₅₆₇₈₉₋₊]+", lambda m: "_" + m.group().translate(_SUB), canonical)
                # Keep operator order, case, parentheses and inequality direction.
                # Only whitespace adjacent to operators/punctuation is removed.
                # Do not collapse implicit multiplication into identifier names.
                canonical = re.sub(r"\s+", " ", canonical)
                canonical = re.sub(r"\s*([=≈≃≅≠≤≥<>+*/×·÷^(),\[\]{}-])\s*", r"\1", canonical)
                result.append({"block": i, "token": candidate, "signature": canonical})
    return result


def _diff(left: list[dict], right: list[dict], key) -> dict:
    l: dict[Any, list[dict]] = defaultdict(list)
    r: dict[Any, list[dict]] = defaultdict(list)
    for item in left:
        l[key(item)].append(item)
    for item in right:
        r[key(item)].append(item)
    lk, rk = Counter({k: len(v) for k, v in l.items()}), Counter({k: len(v) for k, v in r.items()})
    unmatched_source = []
    unmatched_target = []
    for k in sorted(lk.keys() | rk.keys(), key=repr):
        if lk[k] > rk[k]:
            unmatched_source.append({"signature": k if isinstance(k, str) else list(k),
                                     "count": lk[k]-rk[k], "occurrences": l[k]})
        if rk[k] > lk[k]:
            unmatched_target.append({"signature": k if isinstance(k, str) else list(k),
                                     "count": rk[k]-lk[k], "occurrences": r[k]})
    return {
        "matched_count": sum((lk & rk).values()),
        "unmatched_source": unmatched_source, "unmatched_target": unmatched_target,
    }


def compare_documents(source_blocks: list[str], target_blocks: list[str]) -> dict:
    """Return a JSON-serializable, cautious audit of numeric/unit/math tokens.

    Block indices are zero-based indices into caller inputs. Counts are
    document-wide multisets and not positional pairing, because translation
    often reorders or splits paragraphs. Matched counts do not prove that the
    numbers occur in the same context. Unmatched counts are review candidates.
    No unit conversion, language semantic comparison, OCR repair, or automated
    correction is performed.
    """
    if not isinstance(source_blocks, list) or not isinstance(target_blocks, list):
        raise TypeError("inputs must be lists of strings")
    if any(not isinstance(b, str) for b in source_blocks + target_blocks):
        raise TypeError("all blocks must be strings")
    src, amb_s = _numeric_inventory(source_blocks)
    dst, amb_t = _numeric_inventory(target_blocks)
    numeric = [x for x in src if x["role"] == "numeric_literal"], [x for x in dst if x["role"] == "numeric_literal"]
    refs = [x for x in src if x["role"] != "numeric_literal"], [x for x in dst if x["role"] != "numeric_literal"]
    se, te = _equation_inventory(source_blocks), _equation_inventory(target_blocks)
    numdiff = _diff(*numeric, lambda x: (x["number"], x["unit"]))
    eqdiff = _diff(se, te, lambda x: x["signature"])
    refdiff = _diff(*refs, lambda x: (x["number"], x["unit"]))
    has_flags = bool(
        amb_s or amb_t or numdiff["unmatched_source"] or numdiff["unmatched_target"]
        or eqdiff["unmatched_source"] or eqdiff["unmatched_target"]
        or refdiff["unmatched_source"] or refdiff["unmatched_target"]
    )
    findings = []
    for category, delta in (
        ("numeric_unit", numdiff), ("equation_token", eqdiff), ("reference_candidate", refdiff)
    ):
        for side in ("source", "target"):
            for item in delta["unmatched_" + side]:
                findings.append({
                    "category": category,
                    "severity": "review" if category != "reference_candidate" else "info",
                    "message": f"{item['count']} unmatched {category} occurrence(s) on {side}; inspect original context.",
                    "signature": item["signature"],
                    "source": item["occurrences"] if side == "source" else [],
                    "target": item["occurrences"] if side == "target" else [],
                })
    for side, entries in (("source", amb_s), ("target", amb_t)):
        for item in entries:
            findings.append({
                "category": "ambiguous_numeric_notation", "severity": "review",
                "message": f"Unresolved numeric notation on {side}: {item['reason']}.",
                "source": [item] if side == "source" else [],
                "target": [item] if side == "target" else [],
            })
    return {
        "schema_version": "1.0",
        "summary": {
            "source_block_count": len(source_blocks), "target_block_count": len(target_blocks),
            "finding_count": len(findings), "review_count": sum(x["severity"] == "review" for x in findings),
            "info_count": sum(x["severity"] == "info" for x in findings),
        },
        "findings": findings,
        "status": "review_candidates_found" if has_flags else "no_token_differences_detected",
        "source_block_count": len(source_blocks), "target_block_count": len(target_blocks),
        "numeric_and_unit_comparison": numdiff,
        "equation_token_comparison": eqdiff,
        "reference_candidate_comparison": refdiff,
        "ambiguous_numbers": {"source": amb_s, "target": amb_t},
        "counts": {"source_numeric_literals": len(numeric[0]), "target_numeric_literals": len(numeric[1]),
                   "source_equation_candidates": len(se), "target_equation_candidates": len(te),
                   "source_reference_candidates": len(refs[0]), "target_reference_candidates": len(refs[1])},
        "limitations": [
            "Heuristic token inventory only; no semantic alignment or translation quality judgement.",
            "Identical counts may hide wrong local context; unequal counts may be legitimate rephrasing.",
            "Recognized units are compared literally (case-sensitive), with no conversion or dimensional reasoning; unrecognized units are not validated.",
            "ASCII decimal/thousands commas and invalid numeric notation are flagged, not silently normalized.",
            "Equation candidate comparison preserves operator direction/order but does not establish algebraic equivalence; image equations and OCR gaps may be missed.",
            "Reference classification is approximate; table labels, date fragments and numbering may be misclassified.",
            "Inspect original source and target passages before editing; absence of flags is not evidence of correctness."
        ]
    }
