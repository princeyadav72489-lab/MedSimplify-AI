"""Handwritten / low-quality document reading with a Gemini vision model.

Privacy: unlike the printed path, the *image itself* leaves the machine, and patient names or
phone numbers on it cannot be scrubbed locally. The upload route therefore requires explicit
consent, and results stay unverified until the user confirms them.
"""

import json
import logging
import math
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pymupdf
from pydantic import BaseModel

from backend.config import get_settings
from backend.services.parser_service import ParsedResult
from backend.utils.image_proc import decode_image, prepare_for_vision
from backend.utils.retry import call_with_fallback

log = logging.getLogger(__name__)

_MAX_PDF_PAGES = 5
_MAX_ROWS = 100

PROMPT = """\
You are transcribing a photo or scan of a medical document (often a doctor's handwritten note)
for a patient-education tool. Extract ONLY lab test results or measurements that are explicitly
written with a numeric value.

Rules:
- test_name: as written (e.g. "SGPT", "TSH", "Hb"). value: the number you can read.
- unit: only if written, else null. ref_min / ref_max: only if a reference range is written,
  else null.
  NEVER supply a typical or normal range yourself.
- If a value is illegible or ambiguous, SKIP that item. Never guess a digit.
- Do not include medicines, doses, diagnoses, symptoms, or advice. Do not interpret anything.
- Ignore patient name, ID numbers, phone numbers, addresses: do not output them.
- report_date: a visit/collection/report date if clearly visible, as YYYY-MM-DD (dates on Indian
  documents are day-first), else null.
Return JSON only.
"""


class VisionRow(BaseModel):
    test_name: str
    value: float
    unit: str | None = None
    ref_min: float | None = None
    ref_max: float | None = None


class VisionOut(BaseModel):
    report_date: str | None = None
    results: list[VisionRow] = []


class VisionUnavailable(RuntimeError):
    """Vision reader cannot be used (no API key) or the API call failed."""


@dataclass(frozen=True)
class VisionExtraction:
    results: list[ParsedResult]
    report_date: date | None


def _call_gemini_vision(images: list[bytes]) -> str:  # isolated so tests can patch it
    settings = get_settings()
    if not settings.gemini_api_key:
        raise VisionUnavailable(
            "Handwriting reading needs a Gemini API key. Set GEMINI_API_KEY in .env and restart."
        )
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    parts = [types.Part.from_bytes(data=img, mime_type="image/jpeg") for img in images]
    try:
        resp = call_with_fallback(
            lambda model: client.models.generate_content(
                model=model,
                contents=[*parts, PROMPT],
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    response_mime_type="application/json",
                    response_schema=VisionOut,
                    max_output_tokens=4096,
                ),
            ),
            settings.gemini_models,
        )
    except Exception as exc:
        raise VisionUnavailable(f"Vision service error: {exc}") from exc
    return resp.text or ""


def _sane(row: VisionRow) -> ParsedResult | None:
    """Drop rows that are implausible, so one bad read cannot poison the table."""
    name = " ".join(row.test_name.split())[:120]
    nums = [row.value, row.ref_min, row.ref_max]
    if not name or any(n is not None and (not math.isfinite(n) or abs(n) > 1e7) for n in nums):
        return None
    if row.ref_min is not None and row.ref_max is not None and row.ref_min > row.ref_max:
        return ParsedResult(name, row.value, (row.unit or "").strip()[:40] or None, None, None)
    return ParsedResult(
        name, row.value, (row.unit or "").strip()[:40] or None, row.ref_min, row.ref_max
    )


def _parse_response(raw: str) -> VisionExtraction:
    try:
        data = VisionOut.model_validate(json.loads(raw))
    except (ValueError, TypeError) as exc:
        raise VisionUnavailable("The vision model returned an unreadable response.") from exc

    seen: set[tuple[str, float]] = set()
    results: list[ParsedResult] = []
    for row in data.results[:_MAX_ROWS]:
        parsed = _sane(row)
        if parsed is None or (parsed.test_name.casefold(), parsed.observed_value) in seen:
            continue
        seen.add((parsed.test_name.casefold(), parsed.observed_value))
        results.append(parsed)

    detected = None
    if data.report_date:
        try:
            d = datetime.strptime(data.report_date.strip(), "%Y-%m-%d").date()
            detected = d if date(1990, 1, 1) <= d <= date.today() else None
        except ValueError:
            detected = None
    return VisionExtraction(results, detected)


def _images_from(path: Path) -> list[bytes]:
    if path.suffix.lower() == ".pdf":
        dpi = get_settings().ocr_dpi
        with pymupdf.open(path) as doc:
            pages = [p.get_pixmap(dpi=dpi).tobytes("png") for p in list(doc)[:_MAX_PDF_PAGES]]
        return [prepare_for_vision(decode_image(b)) for b in pages]
    return [prepare_for_vision(decode_image(path.read_bytes()))]


def extract_handwritten(path: Path) -> VisionExtraction:
    """Read test names/values from an image or PDF with the vision model."""
    images = _images_from(path)
    return _parse_response(_call_gemini_vision(images))
