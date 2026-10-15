from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import ChatMessage, Report, User
from backend.database.schemas import AskIn, AskOut, ChatMessageOut
from backend.services import llm_service
from backend.utils import i18n

router = APIRouter()

_MAX_STORED = 200  # per user; oldest turns are dropped so the table cannot grow unbounded


def _user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    return user


def _messages(db: Session, user_id: int) -> list[ChatMessage]:
    return list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.user_id == user_id)
            .order_by(ChatMessage.message_id)
        )
    )


@router.get("/users/{user_id}/chat", response_model=list[ChatMessageOut])
def chat_history(user_id: int, db: Session = Depends(get_db)) -> list[ChatMessage]:
    _user_or_404(db, user_id)
    return _messages(db, user_id)


@router.post("/users/{user_id}/chat", response_model=AskOut)
def chat(user_id: int, payload: AskIn, db: Session = Depends(get_db)) -> AskOut:
    """Chatbot over ALL of a user's confirmed reports, with the recent conversation as context."""
    _user_or_404(db, user_id)
    reports = list(db.scalars(select(Report).where(Report.user_id == user_id)))
    turns = [(m.role, m.text) for m in _messages(db, user_id)]

    if reports and not any(r.verified and r.results for r in reports):
        # Reports exist but none is confirmed yet (OCR / handwriting): say so instead of
        # answering "not in your report", which would look like a bug.
        answer, source = i18n.VERIFY_FIRST[payload.language], "fallback"
    else:
        answer, source = llm_service.answer_history(
            reports, payload.question, turns, payload.language
        )

    db.add(ChatMessage(user_id=user_id, role="user", text=payload.question))
    db.add(ChatMessage(user_id=user_id, role="assistant", text=answer, source=source))
    db.flush()
    for stale in _messages(db, user_id)[:-_MAX_STORED]:
        db.delete(stale)
    db.commit()
    return AskOut(answer=answer, source=source)


@router.delete("/users/{user_id}/chat", status_code=204)
def clear_chat(user_id: int, db: Session = Depends(get_db)) -> None:
    _user_or_404(db, user_id)
    for m in _messages(db, user_id):
        db.delete(m)
    db.commit()
