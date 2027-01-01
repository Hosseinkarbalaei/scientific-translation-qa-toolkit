"""Build real Word equations (OMML) from translation target text.

Contract
--------
* ``$...$`` and ``\\(...\\)`` in a target segment become an inline Word
  equation (``m:oMath``); ``$$...$$`` becomes a display equation
  (``m:oMathPara``).
* A bare, unambiguous mathematical expression in otherwise Persian prose
  (for example ``C = εA/d`` or ``1e16 cm^-3``) is also converted. Ordinary
  Persian sentences are never converted.
* Inside an equation, variables and symbols stay Latin/Greek; digits are
  Persian by default and can be switched to Latin with ``equation_digits``.
* Prose digits become Persian digits with the Persian decimal separator
  (٫) and thousands separator (٬).
* A malformed formula never breaks the document: it falls back to plain
  text and is reported as a warning by the caller.

Supported notation: fractions (``a/b`` and ``\\frac{a}{b}``), powers
(``x^2``, ``x^{...}``), subscripts (``V_T``, ``I_s``), roots (``√(LC)``,
``\\sqrt{...}``), Greek letters by name or character, common electrical
symbols (Ω μ ε Δ π ∞ ≈ ≤ ≥ × ÷ ± −), functions such as ``exp(...)`` and
scientific notation such as ``1e16``.
"""
from __future__ import annotations

import re

PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
_TO_PERSIAN = str.maketrans("0123456789", PERSIAN_DIGITS)
_TO_LATIN = str.maketrans(PERSIAN_DIGITS + "٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "Delta": "Δ",
    "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "pi": "π", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "phi": "φ", "omega": "ω", "Omega": "Ω", "infty": "∞",
    "approx": "≈", "leq": "≤", "geq": "≥", "neq": "≠", "times": "×",
    "div": "÷", "pm": "±", "cdot": "·", "propto": "∝", "partial": "∂",
    "nabla": "∇", "sum": "∑", "int": "∫", "prod": "∏", "to": "→",
    "angle": "∠", "perp": "⊥", "parallel": "∥", "deg": "°",
}
FUNCTIONS = {"exp", "log", "ln", "sin", "cos", "tan", "sinh", "cosh", "tanh", "min", "max", "lim"}
UNITS = {"cm", "mm", "nm", "um", "µm", "m", "km", "s", "ms", "us", "µs", "ns", "Hz", "kHz", "MHz", "GHz",
         "V", "mV", "A", "mA", "uA", "µA", "W", "mW", "F", "pF", "nF", "uF", "µF", "H", "mH", "uH", "µH",
         "K", "eV", "ohm", "Ω", "C", "Pa", "J", "N", "T"}

_MARKED = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$|\\\((.+?)\\\)", re.DOTALL)
# A bare math run: starts with a letter/digit/Greek/sqrt and contains only
# math characters. It is converted only when it also contains a clear math
# signal (=, ^, _, √ or a unit exponent), so plain words stay prose.
_BARE = re.compile(
    r"[A-Za-z0-9α-ωΑ-ΩµεΔπΩ√][A-Za-z0-9α-ωΑ-ΩµεΔπΩ√\s\.\,\+\-\−\=\≈\≤\≥\<\>\×\÷\±\·\*/\(\)\^\_∞]*"
)
_MATH_SIGNAL = re.compile(r"[=^_√≈≤≥]")


def persian_digits(text: str) -> str:
    """Convert prose digits to Persian digits and separators."""
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "٬", text)
    text = re.sub(r"(?<=\d)\.(?=\d)", "٫", text)
    text = re.sub(r"(?<=\d)%", "٪", text)
    return text.translate(_TO_PERSIAN)


_ZWNJ = "\u200c"


def persian_typography(text: str) -> str:
    """Safe Persian spacing fixes: ZWNJ forms and number/unit spacing."""
    text = re.sub(r"\b(ن?می)\s+(شود|شوند|کنم|کنی|کند|کنیم|کنید|کنند|توان|تواند)\b",
                  r"\1" + _ZWNJ + r"\2", text)
    text = re.sub(r"(\S)\s+(ها|های|هایی)(?=[\s\.\،؛:؟!\)]|$)", r"\1" + _ZWNJ + r"\2", text)
    # A space between a number and a following Persian word or unit.
    text = re.sub(r"(\d)([\u0600-\u06ff])", r"\1 \2", text)
    text = re.sub(r"\s+([،؛:؟!٪])", r"\1", text)
    text = re.sub(r"([،؛])(\S)", r"\1 \2", text)
    return text


def _format_number(token: str, digits: str) -> str:
    token = token.translate(_TO_LATIN)
    if digits == "fa":
        return token.replace(".", "٫").translate(_TO_PERSIAN)
    return token


class EquationError(ValueError):
    pass


_TOKEN = re.compile(
    r"\s*(?:(?P<number>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|"
    r"(?P<command>\\[A-Za-z]+)|"
    r"(?P<name>[A-Za-z]+)|"
    r"(?P<symbol>[α-ωΑ-ΩµεΔπΩ∞≈≤≥≠×÷±·∝∂∇∑∫√])|"
    r"(?P<op>[+\-−=<>^_/(){}*,|°%\[\];&]))"
)


def _tokenize(source: str) -> list[tuple[str, str]]:
    source = source.translate(_TO_LATIN).replace("٫", ".")
    tokens, pos = [], 0
    while pos < len(source):
        if source[pos].isspace():
            pos += 1
            continue
        match = _TOKEN.match(source, pos)
        if not match or match.end() == pos:
            raise EquationError(f"Unsupported character in equation: {source[pos]!r}")
        pos = match.end()
        kind = match.lastgroup
        tokens.append((kind, match.group(kind)))
    return tokens


def _el(tag: str):
    from docx.oxml import OxmlElement

    return OxmlElement("m:" + tag)


_M_VAL = "{http://schemas.openxmlformats.org/officeDocument/2006/math}val"


def _run(text: str, *, upright: bool = False):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    run = _el("r")
    if upright:
        r_pr = _el("rPr")
        sty = _el("sty")
        sty.set(_M_VAL, "p")
        r_pr.append(sty)
        run.append(r_pr)
    # Word expects a Cambria Math run font on equation runs.
    w_r_pr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        fonts.set(qn(attr), "Cambria Math")
    w_r_pr.append(fonts)
    run.append(w_r_pr)
    node = _el("t")
    node.text = text
    run.append(node)
    return run


def _fraction(numerator: list, denominator: list):
    f_pr = _el("fPr")
    f_type = _el("type")
    f_type.set(_M_VAL, "bar")
    f_pr.append(f_type)
    return _wrap("f", [f_pr, _wrap("num", numerator), _wrap("den", denominator)])


def _radical(radicand: list):
    rad_pr = _el("radPr")
    deg_hide = _el("degHide")
    deg_hide.set(_M_VAL, "1")
    rad_pr.append(deg_hide)
    return _wrap("rad", [rad_pr, _el("deg"), _wrap("e", radicand)])


def _wrap(tag: str, children: list):
    element = _el(tag)
    for child in children:
        element.append(child)
    return element


class _Parser:
    def __init__(self, source: str, digits: str):
        self.tokens = _tokenize(source)
        self.pos = 0
        self.digits = digits

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def take(self, value: str | None = None):
        kind, token = self.peek()
        if value is not None and token != value:
            raise EquationError(f"Expected {value!r} in equation, found {token!r}")
        self.pos += 1
        return kind, token

    def parse(self) -> list:
        if not self.tokens:
            raise EquationError("Empty equation")
        result = self.expression()
        if self.pos != len(self.tokens):
            raise EquationError("Trailing tokens in equation")
        return result

    def expression(self) -> list:
        sign = []
        if self.peek()[1] in {"+", "-", "−"}:
            _, op = self.take()
            sign = [_run("−" if op == "-" else op)]
        result = sign + self.term()
        while self.peek()[1] in {"+", "-", "−", "=", "<", ">", ","} or self.peek()[1] in {"≈", "≤", "≥", "≠", "±", "∝"}:
            _, op = self.take()
            result = result + [_run("−" if op == "-" else "،" if op == "," else op)] + self.term()
        return result

    def term(self) -> list:
        result = self.factor()
        while True:
            kind, token = self.peek()
            if token in {"*", "×", "·"}:
                self.take()
                result = result + [_run("×" if token == "*" else token)] + self.factor()
            elif token in {"/", "÷"}:
                self.take()
                denominator = self.factor()
                result = [_fraction(result, denominator)]
            elif kind in {"number", "name", "symbol", "command"} or token == "(":
                result = result + self.factor()  # implicit multiplication
            else:
                return result

    def factor(self) -> list:
        base = self.atom()
        while self.peek()[1] in {"°", "%"}:
            _, mark = self.take()
            base = base + [_run("°" if mark == "°" else "٪", upright=True)]
        sub = sup = None
        while self.peek()[1] in {"^", "_"}:
            _, op = self.take()
            script = self.script()
            if op == "^":
                sup = script
            else:
                sub = script
        if sub is not None and sup is not None:
            return [_wrap("sSubSup", [_wrap("e", base), _wrap("sub", sub), _wrap("sup", sup)])]
        if sup is not None:
            return [_wrap("sSup", [_wrap("e", base), _wrap("sup", sup)])]
        if sub is not None:
            return [_wrap("sSub", [_wrap("e", base), _wrap("sub", sub)])]
        return base

    def script(self) -> list:
        if self.peek()[1] == "{":
            self.take("{")
            result = self.expression()
            self.take("}")
            return result
        sign = []
        if self.peek()[1] in {"+", "-", "−"}:
            _, op = self.take()
            sign = [_run("−" if op == "-" else op)]
        return sign + self.atom()

    def group(self, closing: str) -> list:
        result = self.expression()
        self.take(closing)
        return result

    def atom(self) -> list:
        kind, token = self.peek()
        if kind == "number":
            self.take()
            match = re.fullmatch(r"(\d+(?:\.\d+)?)[eE]([+-]?\d+)", token)
            if match:
                mantissa, exponent = match.groups()
                exp_nodes = ([_run("−")] if exponent.startswith("-") else []) + [
                    _run(_format_number(exponent.lstrip("+-"), self.digits), upright=True)
                ]
                ten = _wrap("sSup", [_wrap("e", [_run(_format_number("10", self.digits), upright=True)]),
                                      _wrap("sup", exp_nodes)])
                if mantissa in {"1", "1.0"}:
                    return [ten]
                return [_run(_format_number(mantissa, self.digits), upright=True), _run("×"), ten]
            return [_run(_format_number(token, self.digits), upright=True)]
        if kind == "symbol":
            self.take()
            if token == "√":
                radicand = self.script() if self.peek()[1] != "(" else self._paren_content()
                return [_radical(radicand)]
            return [_run(token)]
        if kind == "command":
            self.take()
            name = token[1:]
            if name in {"frac", "dfrac", "tfrac"}:
                numerator = self.script()
                denominator = self.script()
                return [_fraction(numerator, denominator)]
            if name == "sqrt":
                radicand = self.script()
                return [_radical(radicand)]
            if name in {"int", "sum", "prod"}:
                return self._nary(GREEK[name])
            if name == "lim":
                return self._limit()
            if name in {"vec", "hat", "bar", "dot", "tilde"}:
                return self._accent({"vec": "⃗", "hat": "̂", "bar": "̅",
                                     "dot": "̇", "tilde": "̃"}[name])
            if name == "matrix":
                return self._matrix()
            if name in {"text", "mathrm", "mathbf", "operatorname"}:
                return [_run(self._raw_group(), upright=True)]
            if name in {"left", "right"}:
                kind2, token2 = self.take()
                return [_run(token2)]
            if name in GREEK:
                return [_run(GREEK[name])]
            if name in FUNCTIONS:
                return self._function(name)
            raise EquationError(f"Unsupported equation command: {token}")
        if kind == "name":
            self.take()
            if token in FUNCTIONS:
                return self._function(token)
            if token in GREEK:
                return [_run(GREEK[token])]
            if len(token) == 1 or token in UNITS:
                return [_run(token, upright=token in UNITS)]
            # A multi-letter variable such as VT or Is stays one symbol.
            return [_run(token)]
        if token == "(":
            content = self._paren_content()
            return [_run("(")] + content + [_run(")")]
        if token == "[":
            self.take("[")
            return [_run("[")] + self.group("]") + [_run("]")]
        if token == "|":
            self.take("|")
            content = self.expression()
            self.take("|")
            return [_run("|")] + content + [_run("|")]
        if token == "{":
            self.take("{")
            return self.group("}")
        raise EquationError(f"Unexpected token in equation: {token!r}")

    def _limits(self):
        sub = sup = None
        while self.peek()[1] in {"^", "_"}:
            _, op = self.take()
            if op == "^":
                sup = self.script()
            else:
                sub = self.script()
        return sub, sup

    def _nary(self, symbol: str) -> list:
        sub, sup = self._limits()
        nary_pr = _el("naryPr")
        chr_el = _el("chr")
        chr_el.set(_M_VAL, symbol)
        nary_pr.append(chr_el)
        for tag, value in (("limLoc", "subSup"), ("grow", "1")):
            el = _el(tag)
            el.set(_M_VAL, value)
            nary_pr.append(el)
        body = self.term() if self.peek()[0] is not None else []
        return [_wrap("nary", [nary_pr, _wrap("sub", sub or []),
                               _wrap("sup", sup or []), _wrap("e", body)])]

    def _limit(self) -> list:
        sub, _ = self._limits()
        body = self.term() if self.peek()[0] is not None else []
        lim = _wrap("limLow", [_wrap("e", [_run("lim", upright=True)]),
                               _wrap("lim", sub or [])])
        return [lim] + body

    def _accent(self, mark: str) -> list:
        acc_pr = _el("accPr")
        chr_el = _el("chr")
        chr_el.set(_M_VAL, mark)
        acc_pr.append(chr_el)
        return [_wrap("acc", [acc_pr, _wrap("e", self.script())])]

    def _raw_group(self) -> str:
        self.take("{")
        parts = []
        depth = 1
        while self.pos < len(self.tokens):
            _, token = self.take()
            if token == "{":
                depth += 1
            elif token == "}":
                depth -= 1
                if depth == 0:
                    return " ".join(parts)
            parts.append(token)
        raise EquationError("Unclosed group in equation")

    def _matrix(self) -> list:
        self.take("{")
        rows, row, cell = [], [], []
        # Parse cell by cell so & and ; act as separators, not operators.
        while True:
            kind, token = self.peek()
            if token == "}":
                self.take("}")
                row.append(cell)
                rows.append(row)
                break
            if token == "&":
                self.take("&")
                row.append(cell)
                cell = []
                continue
            if token == ";":
                self.take(";")
                row.append(cell)
                rows.append(row)
                row, cell = [], []
                continue
            if kind is None:
                raise EquationError("Unclosed matrix in equation")
            cell = cell + self.factor()
        matrix = _el("m")
        for row_cells in rows:
            mr = _el("mr")
            for cell_nodes in row_cells:
                mr.append(_wrap("e", cell_nodes))
            matrix.append(mr)
        return [_run("["), matrix, _run("]")]

    def _paren_content(self) -> list:
        self.take("(")
        return self.group(")")

    def _function(self, name: str) -> list:
        result = [_run(name, upright=True)]
        if self.peek()[1] == "(":
            result += [_run("(")] + self._paren_content() + [_run(")")]
        return result


def build_equation(source: str, *, digits: str = "fa", display: bool = False):
    """Return an ``m:oMath`` (or ``m:oMathPara``) element for ``source``."""
    if digits not in {"fa", "en"}:
        raise ValueError("equation digits must be 'fa' or 'en'")
    children = _Parser(source.strip(), digits).parse()
    math = _wrap("oMath", children)
    if display:
        return _wrap("oMathPara", [math])
    return math


def split_math(text: str) -> list[tuple[str, str]]:
    """Split target text into (kind, chunk): text, math or display chunks."""
    chunks: list[tuple[str, str]] = []
    position = 0
    for match in _MARKED.finditer(text):
        if match.start() > position:
            chunks.extend(_split_bare(text[position:match.start()]))
        if match.group(1) is not None:
            chunks.append(("display", match.group(1).strip()))
        else:
            chunks.append(("math", (match.group(2) or match.group(3)).strip()))
        position = match.end()
    if position < len(text):
        chunks.extend(_split_bare(text[position:]))
    return [(kind, chunk) for kind, chunk in chunks if chunk]


def _split_bare(text: str) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    position = 0
    for match in _BARE.finditer(text):
        candidate = match.group(0)
        stripped = candidate.strip(" .,")
        if not _MATH_SIGNAL.search(stripped) or not re.search(r"[A-Za-zα-ωΑ-ΩµεΔπΩ√]", stripped):
            continue
        # A lone word with an underscore in prose (file_name) is not math.
        if "=" not in stripped and "√" not in stripped and not re.search(r"\d\s*[\^_]|[\^_]\s*[+-]?\d|cm|mm|nm", stripped):
            continue
        start = match.start() + (len(candidate) - len(candidate.lstrip()))
        end = start + len(stripped)
        if start > position:
            chunks.append(("text", text[position:start]))
        chunks.append(("math", stripped))
        position = end
    if position < len(text):
        chunks.append(("text", text[position:]))
    return chunks
