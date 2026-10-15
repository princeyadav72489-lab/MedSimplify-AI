from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.schemas import AskIn, AskOut
from backend.routes.analysis import get_report_or_404
from backend.services import llm_service
from backend.utils import i18n

router = APIRouter()


@router.post("/report/{report_id}/ask", response_model=AskOut)
def ask(report_id: int, payload: AskIn, db: Session = Depends(get_db)) -> AskOut:
    report = get_report_or_404(db, report_id)
    if not report.verified:
        return AskOut(answer=i18n.VERIFY_FIRST[payload.language], source="fallback")
    answer, source = llm_service.answer(report.results, payload.question, payload.language)
    return AskOut(answer=answer, source=source)
