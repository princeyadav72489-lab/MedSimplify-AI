"""Safety layer around the LLM: PII scrubbing in, grounding/diagnosis checks out."""

import re

_INDIC_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# ---------- input side ----------

_PII_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){9,12}(?!\d)"), "[number]"),
    (
        re.compile(
            r"(?i:\b(?:patient|name|mr|mrs|ms|dr))\b\.?\s*:?\s*[A-Z][a-z.']+(?:\s[A-Z][a-z.']+){0,2}"
        ),
        "[name]",
    ),
]


def scrub_pii(text: str) -> str:
    """Remove emails, phone/ID numbers and labelled names before text leaves the backend."""
    for pattern, repl in _PII_PATTERNS:
        text = pattern.sub(repl, text)
    return text


# ---------- output side ----------

# Any disease/condition name in model output is rejected: this app never diagnoses.
_DISEASE_TERMS = [
    "diabetes", "diabetic", "prediabetes", "anemia", "anaemia", "leukemia", "leukaemia",
    "cancer", "tumor", "tumour", "hypothyroidism", "hyperthyroidism", "thyroid disease",
    "hypertension", "kidney disease", "kidney failure", "renal failure", "liver disease",
    "hepatitis", "cirrhosis", "infection", "sepsis", "malaria", "dengue", "typhoid",
    "heart disease", "heart attack", "cardiovascular disease", "hyperlipidemia",
    "dyslipidemia", "hypoglycemia", "hyperglycemia", "gout", "arthritis", "thalassemia",
    "मधुमेह", "डायबिटीज", "रक्ताल्पता", "एनीमिया", "कैंसर", "थायराइड रोग", "संक्रमण",
    "मधुमेहाचा", "अ‍ॅनिमिया", "कर्करोग", "संसर्ग",
]  # fmt: skip
_DISEASE_RE = re.compile("|".join(re.escape(t) for t in _DISEASE_TERMS), re.IGNORECASE)
_DIAGNOSIS_RE = re.compile(
    r"\byou (?:likely |probably |definitely )?(?:have|are suffering|suffer|are diagnosed)\b"
    r"|\bdiagnos(?:ed|is) (?:with|of)\b",
    re.IGNORECASE,
)
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def _numbers(text: str) -> set[float]:
    return {float(n) for n in _NUMBER_RE.findall(text.translate(_INDIC_DIGITS))}


def validate_output(output: str, context: str, *, extra_allowed: int = 0) -> list[str]:
    """Return a list of violations (empty = safe).

    * no disease names / "you have ..." phrasing
    * every number must appear in the report context (no invented values)
    """
    problems: list[str] = []
    if _DISEASE_RE.search(output):
        problems.append("mentions a disease or condition")
    if _DIAGNOSIS_RE.search(output):
        problems.append("uses diagnostic phrasing")

    allowed = _numbers(context) | {float(i) for i in range(1, extra_allowed + 1)}
    invented = _numbers(output) - allowed
    if invented:
        problems.append(f"contains numbers not in the report: {sorted(invented)}")
    return problems
