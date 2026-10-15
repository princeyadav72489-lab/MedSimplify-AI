"""Thin HTTP client for the FastAPI backend. The browser never sees the LLM key."""

import os
from typing import Any

import requests

BASE_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000")
TIMEOUT = 120  # OCR + LLM can be slow


class ApiError(RuntimeError):
    pass


class BackendDown(ApiError):
    pass


def _call(method: str, path: str, **kwargs: Any) -> Any:
    try:
        resp = requests.request(method, BASE_URL + path, timeout=TIMEOUT, **kwargs)
    except requests.ConnectionError as exc:
        raise BackendDown(str(exc)) from exc
    if not resp.ok:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text
        if isinstance(detail, list):  # pydantic validation errors
            detail = "; ".join(str(d.get("msg", d)) for d in detail)
        raise ApiError(str(detail))
    return None if resp.status_code == 204 else resp.json()


def create_user(full_name: str, email: str) -> dict:
    return _call("POST", "/users", json={"full_name": full_name, "email": email})


def upload_report(
    user_id: int,
    filename: str,
    data: bytes,
    mime: str,
    report_date=None,
    handwritten: bool = False,
    consent: bool = False,
) -> dict:
    form = {
        "user_id": user_id,
        "handwritten": str(handwritten).lower(),
        "consent": str(consent).lower(),
    }
    if report_date:
        form["report_date"] = report_date.isoformat()
    return _call("POST", "/upload-report", data=form, files={"file": (filename, data, mime)})


def analyze(report_id: int, language: str) -> dict:
    return _call("POST", "/analyze-report", json={"report_id": report_id, "language": language})


def update_results(report_id: int, results: list[dict], report_date=None) -> dict:
    body: dict = {"results": results}
    if report_date:
        body["report_date"] = report_date.isoformat()
    return _call("PUT", f"/report/{report_id}/results", json=body)


def ask(report_id: int, question: str, language: str) -> dict:
    return _call(
        "POST", f"/report/{report_id}/ask", json={"question": question, "language": language}
    )


def history(user_id: int) -> list[dict]:
    return _call("GET", "/reports/history", params={"user_id": user_id})


def tracked_tests(user_id: int) -> list[str]:
    return _call("GET", "/reports/tests", params={"user_id": user_id})


def comparison(user_id: int, test_name: str) -> dict:
    return _call("GET", "/reports/comparison", params={"user_id": user_id, "test_name": test_name})


def overview(user_id: int, language: str) -> dict:
    return _call("GET", f"/users/{user_id}/overview", params={"language": language})


def chat_history(user_id: int) -> list[dict]:
    return _call("GET", f"/users/{user_id}/chat")


def chat(user_id: int, question: str, language: str) -> dict:
    return _call(
        "POST", f"/users/{user_id}/chat", json={"question": question, "language": language}
    )


def clear_chat(user_id: int) -> None:
    _call("DELETE", f"/users/{user_id}/chat")
