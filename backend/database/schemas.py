from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["en", "hi", "mr"]
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class UserIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    email: str = Field(max_length=255, pattern=EMAIL_PATTERN)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    full_name: str
    email: str


class UploadOut(BaseModel):
    report_id: int
    file_name: str
    status: str = "Uploaded"


class ResultIn(BaseModel):
    test_name: str = Field(min_length=1, max_length=120)
    observed_value: float
    unit: str | None = Field(default=None, max_length=40)
    ref_min: float | None = None
    ref_max: float | None = None


class ResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    result_id: int
    test_name: str
    observed_value: float
    unit: str | None
    ref_min: float | None
    ref_max: float | None
    status: str


class ResultsUpdateIn(BaseModel):
    results: list[ResultIn] = Field(max_length=200)
    report_date: date | None = None


class AnalyzeIn(BaseModel):
    report_id: int
    language: Language = "en"


class AnalyzeOut(BaseModel):
    report_id: int
    report_date: date
    language: Language
    results: list[ResultOut]
    summary_explanation: str
    short_summary: str = ""
    explanation_source: Literal["ai", "fallback", "none"]
    notice: str | None = None
    source: Literal["printed", "handwritten"] = "printed"
    verified: bool = True
    disclaimer: str


class ReportOut(BaseModel):
    report_id: int
    file_name: str
    report_date: date
    upload_date: datetime
    source: Literal["printed", "handwritten"]
    verified: bool
    results: list[ResultOut]


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    language: Language = "en"


class AskOut(BaseModel):
    answer: str
    source: Literal["ai", "fallback"]


class HistoryItem(BaseModel):
    report_id: int
    date: date
    file_name: str
    upload_date: datetime
    result_count: int


class SeriesPoint(BaseModel):
    report_id: int
    date: date
    value: float
    unit: str | None
    ref_min: float | None
    ref_max: float | None
    status: str


class ComparisonOut(BaseModel):
    test_name: str
    series: list[SeriesPoint]


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: Literal["user", "assistant"]
    text: str
    source: Literal["ai", "fallback"] | None = None
    created_at: datetime


class TestChange(BaseModel):
    __test__ = False

    test_name: str
    unit: str | None
    readings: int
    latest_date: date
    latest_value: float
    latest_status: str
    previous_value: float | None
    change: Literal["up", "down", "same", "new"]


class OverviewOut(BaseModel):
    report_count: int
    confirmed_count: int
    first_date: date | None
    last_date: date | None
    summary: str
    tests: list[TestChange]
