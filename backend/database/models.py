from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    reports: Mapped[list["Report"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Report(Base):
    __tablename__ = "reports"

    report_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    report_date: Mapped[date] = mapped_column(Date, nullable=False)
    # False until the date is detected in the document or confirmed by the user.
    date_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    upload_date: Mapped[datetime] = mapped_column(DateTime, default=_now)
    # "printed" (OCR + regex) or "handwritten" (Gemini vision).
    source: Mapped[str] = mapped_column(String(20), default="printed", server_default="printed")
    # Handwritten extractions stay unverified until the user confirms or corrects the values.
    verified: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    # Set only while the raw upload is awaiting parsing; cleared once it is deleted.
    stored_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    # {language_code: explanation_text} cache of AI explanations.
    explanations: Mapped[dict] = mapped_column(JSON, default=dict)

    user: Mapped[User] = relationship(back_populates="reports")
    results: Mapped[list["TestResult"]] = relationship(
        back_populates="report", cascade="all, delete-orphan", order_by="TestResult.result_id"
    )


class TestResult(Base):
    __test__ = False  # not a pytest class
    __tablename__ = "test_results"

    result_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.report_id", ondelete="CASCADE"), nullable=False, index=True
    )
    test_name: Mapped[str] = mapped_column(String(120), nullable=False)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(40), nullable=True)
    ref_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    ref_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)

    report: Mapped[Report] = relationship(back_populates="results")


class ChatMessage(Base):
    """One turn of a user's history-wide chat, kept so the conversation survives refreshes."""

    __tablename__ = "chat_messages"

    message_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(10), nullable=False)  # "user" | "assistant"
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str | None] = mapped_column(String(10), nullable=True)  # "ai" | "fallback"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
