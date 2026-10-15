"""Deterministic extraction of (test, value, unit, reference range) rows from report text."""

import re
from dataclasses import dataclass
from datetime import date, datetime

_N = r"\d[\d,]*(?:\.\d+)?"

# The reference range sits at the end of a lab line; find it first, then parse the head.
_RANGE_RE = re.compile(
    rf"""
    (?<![\d.,])\(?\s*(?:
        (?P<lo>{_N})\s*(?:-|–|—|to)\s*(?P<hi>{_N})
      | (?:<=|<|≤|up\s*to|less\s+than)\s*(?P<lt>{_N})
      | (?:>=|>|≥|greater\s+than|more\s+than)\s*(?P<gt>{_N})
    )\s*\)?\s*(?P<trail>[A-Za-zµμ%/][^\s]*)?\s*$
    """,
    re.VERBOSE | re.IGNORECASE,
)

_HEAD_RE = re.compile(
    rf"^(?P<test>[A-Za-z].*?)\s+(?P<val>{_N})\s*(?P<flag>[HL](?![A-Za-z]))?\s*(?P<unit>.*)$"
)

_UNIT_OK = re.compile(r"^[A-Za-zµμ%/^*0-9.\- ]{0,24}$")
_NOT_A_TEST = re.compile(
    r"^(page|age|date|sample|ref|phone|mobile|tel|id|no\.?|reg|lab|dr\.?|patient|name)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParsedResult:
    test_name: str
    observed_value: float
    unit: str | None
    ref_min: float | None
    ref_max: float | None


def _num(text: str) -> float:
    return float(text.replace(",", ""))


_RESPACE_RULES = [
    # camelCase glue from OCR: "GlucoseFasting" -> "Glucose Fasting" (keeps HbA1c, uIU/mL intact)
    (re.compile(r"(?<=[a-z])(?=[A-Z][a-z])"), " "),
    # a name/unit glued to a value: "SGPT72", "mL0.4", "mg/dL13", "%4-5"
    (re.compile(r"(?<=[A-Za-z%/])(?=\d+\.\d|\d{2,}|\d+\s*[-–<>])"), " "),
    # a value glued to its unit: "7.2%", "126mg/dL" (not the digit inside HbA1c)
    (re.compile(r"(?<![A-Za-z\d.^])(\d+(?:\.\d+)?)(?=[A-Za-z%µμ<>])"), r"\g<1> "),
]


def _respace(line: str) -> str:
    """Re-insert spaces OCR engines sometimes drop. Only used when a line fails to parse as is."""
    for pattern, repl in _RESPACE_RULES:
        line = pattern.sub(repl, line)
    return " ".join(line.split())


def parse_line(line: str) -> ParsedResult | None:
    line = " ".join(line.split())
    if not line:
        return None
    return _parse_spaced(line) or _parse_spaced(_respace(line))


def _parse_spaced(line: str) -> ParsedResult | None:
    rm = _RANGE_RE.search(line)
    if not rm:
        return None
    head = _HEAD_RE.match(line[: rm.start()].strip())
    if not head:
        return None

    test = head["test"].strip(" :.-")
    unit = head["unit"].strip() or (rm["trail"] or "").strip()
    if not test or _NOT_A_TEST.match(test) or not _UNIT_OK.match(unit):
        return None

    ref_min = ref_max = None
    if rm["lo"] is not None:
        ref_min, ref_max = _num(rm["lo"]), _num(rm["hi"])
        if ref_min > ref_max:
            return None
    elif rm["lt"] is not None:
        ref_max = _num(rm["lt"])
    else:
        ref_min = _num(rm["gt"])

    return ParsedResult(test[:120], _num(head["val"]), unit[:40] or None, ref_min, ref_max)


def parse_report(text: str) -> list[ParsedResult]:
    """Parse every recognisable lab line, dropping exact duplicates (e.g. repeated headers)."""
    seen: set[tuple[str, float]] = set()
    out: list[ParsedResult] = []
    for line in text.splitlines():
        parsed = parse_line(line)
        if parsed is None:
            continue
        key = (parsed.test_name.casefold(), parsed.observed_value)
        if key in seen:
            continue
        seen.add(key)
        out.append(parsed)
    return out


_DATE_TOKEN = (
    r"(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}|\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}[ -][A-Za-z]{3,9}[ ,-]+\d{4}|[A-Za-z]{3,9} \d{1,2}, \d{4})"
)
_DATE_LABELS = ("collect", "report", "sample", "receiv")
_DATE_FORMATS = (
    "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%Y-%m-%d",
    "%d-%b-%Y", "%d %b %Y", "%d %B %Y", "%d-%B-%Y", "%d %b, %Y", "%d %B, %Y", "%b %d, %Y",
    "%B %d, %Y",
)  # fmt: skip


def _parse_date(token: str) -> date | None:
    token = " ".join(token.split())
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(token, fmt).date()
        except ValueError:
            continue
    return None


def detect_report_date(text: str) -> date | None:
    """Find a collection/report date near a label. Day-first formats (Indian convention)."""
    today = date.today()
    for label in _DATE_LABELS:
        for m in re.finditer(rf"{label}\w*\b[^\n\d]{{0,30}}{_DATE_TOKEN}", text, re.IGNORECASE):
            d = _parse_date(m.group(1))
            if d and date(1990, 1, 1) <= d <= today:
                return d
    return None
