import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database.db import get_db
from backend.database.models import Report, User
from backend.database.schemas import UploadOut, UserIn, UserOut
from backend.utils.files import read_validated_upload

router = APIRouter()


@router.post("/users", response_model=UserOut)
def get_or_create_user(payload: UserIn, db: Session = Depends(get_db)) -> User:
    """Lightweight identity (no auth): users are keyed by e-mail."""
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(full_name=payload.full_name.strip(), email=email)
        db.add(user)
        db.commit()
    return user


@router.post("/upload-report", response_model=UploadOut)
def upload_report(
    file: UploadFile = File(...),
    user_id: int = Form(...),
    report_date: date | None = Form(None),
    handwritten: bool = Form(False),
    consent: bool = Form(False),
    db: Session = Depends(get_db),
) -> UploadOut:
    settings = get_settings()
    if db.get(User, user_id) is None:
        raise HTTPException(404, "User not found")
    if handwritten and not consent:
        raise HTTPException(
            400,
            "Reading handwriting sends the image to Google Gemini. "
            "Explicit consent is required to continue.",
        )

    ext, data = read_validated_upload(file, settings.max_upload_bytes)

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    stored = settings.upload_dir / f"{uuid.uuid4().hex}{ext}"
    stored.write_bytes(data)

    name = Path(file.filename or f"report{ext}").name[:255]
    report = Report(
        user_id=user_id,
        report_date=report_date or date.today(),
        date_confirmed=report_date is not None,
        file_name=name,
        source="handwritten" if handwritten else "printed",
        verified=not handwritten,
        stored_path=str(stored),
        explanations={},
    )
    db.add(report)
    db.commit()
    return UploadOut(report_id=report.report_id, file_name=name)
