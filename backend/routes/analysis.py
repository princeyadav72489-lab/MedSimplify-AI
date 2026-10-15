import logging
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Report, TestResult
from backend.database.schemas import (
    AnalyzeIn,
    AnalyzeOut,
    ReportOut,
    ResultIn,
    ResultsUpdateIn,
)
from backend.services import (
    document_service,
    llm_service,
    parser_service,
    summary_service,
    vision_service,
)
from backend.services.ocr_service import OCRUnavailable
from backend.services.range_service import analyze_range
from backend.utils import i18n

log = logging.getLogger(__name__)
router = APIRouter()

NO_VALUES_NOTICE = "no_values_detected"
NEEDS_VERIFICATION_NOTICE = "needs_verification"


def get_report_or_404(db: Session, report_id: int) -> Report:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(404, "Report not found")
    return report


def _to_rows(items: list[ResultIn] | list[parser_service.ParsedResult]) -> list[TestResult]:
    return [
        TestResult(
            test_name=i.test_name.strip(),
            observed_value=i.observed_value,
            unit=(i.unit or None),
            ref_min=i.ref_min,
            ref_max=i.ref_max,
            status=analyze_range(i.observed_value, i.ref_min, i.ref_max),
        )
        for i in items
    ]


# Each reader returns (rows, detected date, needs_user_verification).


def _read_printed(path: Path) -> tuple[list[parser_service.ParsedResult], date | None, bool]:
    try:
        text, used_ocr = document_service.extract_text(path)
    except OCRUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    # OCR can drop decimal points or misread digits; embedded PDF text is exact.
    return parser_service.parse_report(text), parser_service.detect_report_date(text), used_ocr


def _read_handwritten(path: Path) -> tuple[list[parser_service.ParsedResult], date | None, bool]:
    try:
        extraction = vision_service.extract_handwritten(path)
    except vision_service.VisionUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    return extraction.results, extraction.report_date, True


def _extract_into(report: Report, db: Session) -> None:
    """Read the stored upload into TestResult rows, then delete the raw file."""
    path = Path(report.stored_path) if report.stored_path else None
    if path is None or not path.exists():
        return
    reader = _read_handwritten if report.source == "handwritten" else _read_printed
    try:
        parsed, detected, needs_verification = reader(path)
    except HTTPException:
        raise
    except Exception as exc:
        log.exception("Text extraction failed for report %s", report.report_id)
        raise HTTPException(
            422, "Could not read this file. Try a clearer scan or a text PDF."
        ) from exc

    report.results = _to_rows(parsed)
    report.verified = not needs_verification
    if detected and not report.date_confirmed:
        report.report_date, report.date_confirmed = detected, True

    path.unlink(missing_ok=True)  # privacy: raw document is not kept after reading
    report.stored_path = None
    db.commit()


def _empty(report: Report, lang: str, notice: str) -> AnalyzeOut:
    return AnalyzeOut(
        report_id=report.report_id, report_date=report.report_date, language=lang,
        results=report.results, summary_explanation="", explanation_source="none",
        notice=notice, source=report.source, verified=report.verified,
        disclaimer=i18n.DISCLAIMER[lang],
    )  # fmt: skip


@router.post("/analyze-report", response_model=AnalyzeOut)
def analyze_report(payload: AnalyzeIn, db: Session = Depends(get_db)) -> AnalyzeOut:
    report = get_report_or_404(db, payload.report_id)
    lang = payload.language

    if not report.results:
        _extract_into(report, db)

    if not report.results:
        return _empty(report, lang, NO_VALUES_NOTICE)

    if not report.verified:
        # OCR/handwriting can misread digits. No explanation until the user confirms the values.
        return _empty(report, lang, NEEDS_VERIFICATION_NOTICE)

    text = (report.explanations or {}).get(lang)
    source = "ai"
    if text is None:
        text, source = llm_service.explain(report.results, lang)
        if source == "ai":  # never cache degraded output
            report.explanations = {**(report.explanations or {}), lang: text}
            db.commit()

    return AnalyzeOut(
        report_id=report.report_id, report_date=report.report_date, language=lang,
        results=report.results, summary_explanation=text, explanation_source=source,
        short_summary=summary_service.report_summary(report.results, lang),
        source=report.source, verified=report.verified, disclaimer=i18n.DISCLAIMER[lang],
    )  # fmt: skip


@router.get("/report/{report_id}", response_model=ReportOut)
def get_report(report_id: int, db: Session = Depends(get_db)) -> Report:
    return get_report_or_404(db, report_id)


@router.put("/report/{report_id}/results", response_model=ReportOut)
def update_results(
    report_id: int, payload: ResultsUpdateIn, db: Session = Depends(get_db)
) -> Report:
    """Replace extracted values with the user's confirmed/corrected ones and re-tag statuses.

    Saving counts as the user's verification, which unlocks explanations and Q&A.
    """
    report = get_report_or_404(db, report_id)
    report.results = _to_rows(payload.results)
    report.explanations = {}  # cached explanations no longer match
    report.verified = True
    if payload.report_date is not None:
        report.report_date = min(payload.report_date, date.today())
        report.date_confirmed = True
    db.commit()
    return report
