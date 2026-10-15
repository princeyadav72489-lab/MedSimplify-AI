from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Report, TestResult, User
from backend.database.schemas import (
    ComparisonOut,
    HistoryItem,
    Language,
    OverviewOut,
    SeriesPoint,
)
from backend.services import summary_service

router = APIRouter()


def _require_user(db: Session, user_id: int) -> None:
    if db.get(User, user_id) is None:
        raise HTTPException(404, "User not found")


@router.get("/reports/history", response_model=list[HistoryItem])
def history(user_id: int, db: Session = Depends(get_db)) -> list[HistoryItem]:
    _require_user(db, user_id)
    rows = db.execute(
        select(Report, func.count(TestResult.result_id))
        .outerjoin(TestResult)
        .where(Report.user_id == user_id)
        .group_by(Report.report_id)
        .order_by(Report.report_date.desc(), Report.report_id.desc())
    ).all()
    return [
        HistoryItem(
            report_id=r.report_id, date=r.report_date, file_name=r.file_name,
            upload_date=r.upload_date, result_count=count,
        )
        for r, count in rows
    ]  # fmt: skip


@router.get("/reports/tests", response_model=list[str])
def tracked_tests(user_id: int, db: Session = Depends(get_db)) -> list[str]:
    """Distinct test names for a user, most frequently reported first."""
    _require_user(db, user_id)
    rows = db.execute(
        select(func.min(TestResult.test_name), func.count(func.distinct(TestResult.report_id)))
        .join(Report)
        .where(Report.user_id == user_id, Report.verified.is_(True))
        .group_by(func.lower(TestResult.test_name))
        .order_by(
            func.count(func.distinct(TestResult.report_id)).desc(), func.min(TestResult.test_name)
        )
    ).all()
    return [name for name, _ in rows]


@router.get("/reports/comparison", response_model=ComparisonOut)
def comparison(user_id: int, test_name: str, db: Session = Depends(get_db)) -> ComparisonOut:
    _require_user(db, user_id)
    rows = db.execute(
        select(TestResult, Report.report_date)
        .join(Report)
        .where(
            Report.user_id == user_id,
            Report.verified.is_(True),  # unconfirmed handwriting never enters trends
            func.lower(TestResult.test_name) == test_name.strip().lower(),
        )
        .order_by(Report.report_date, Report.report_id)
    ).all()
    return ComparisonOut(
        test_name=test_name,
        series=[
            SeriesPoint(
                report_id=t.report_id, date=d, value=t.observed_value, unit=t.unit,
                ref_min=t.ref_min, ref_max=t.ref_max, status=t.status,
            )
            for t, d in rows
        ],
    )  # fmt: skip


@router.get("/users/{user_id}/overview", response_model=OverviewOut)
def overview(user_id: int, language: Language = "en", db: Session = Depends(get_db)) -> OverviewOut:
    """Short, deterministic summary of everything a client has saved, with latest-vs-previous."""
    _require_user(db, user_id)
    reports = list(db.scalars(select(Report).where(Report.user_id == user_id)))
    return summary_service.history_overview(reports, language)
