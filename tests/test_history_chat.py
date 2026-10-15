from backend.services import llm_service
from tests.conftest import make_pdf


def _report(client, user_id, date_line, hba1c, lang="en"):
    lines = [date_line, f"HbA1c {hba1c} % 4.0 - 5.6", "Hemoglobin 13.5 g/dL 13.0 - 17.0"]
    up = client.post(
        "/upload-report",
        data={"user_id": user_id},
        files={"file": ("lab.pdf", make_pdf(lines), "application/pdf")},
    )
    rid = up.json()["report_id"]
    return client.post("/analyze-report", json={"report_id": rid, "language": lang}).json()


def test_report_short_summary_counts_and_flags(client, user_id):
    body = _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2")
    s = body["short_summary"]
    assert "2 tests" in s and "1 above" in s and "1 within" in s
    assert "HbA1c (above)" in s


def test_short_summary_localised(client, user_id):
    s = _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2", "hi")["short_summary"]
    assert "HbA1c" in s and "संदर्भ सीमा" in s


def test_overview_compares_latest_with_previous(client, user_id):
    _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2")
    _report(client, user_id, "Sample Collected on: 10/04/2026", "6.1")
    o = client.get(f"/users/{user_id}/overview", params={"language": "en"}).json()
    assert o["report_count"] == 2 and o["confirmed_count"] == 2
    by = {t["test_name"]: t for t in o["tests"]}
    assert by["HbA1c"]["latest_value"] == 6.1 and by["HbA1c"]["previous_value"] == 7.2
    assert by["HbA1c"]["change"] == "down"
    assert by["Hemoglobin"]["change"] == "same"
    assert "1 lower" in o["summary"] and "1 unchanged" in o["summary"]


def test_overview_empty_user(client, user_id):
    o = client.get(f"/users/{user_id}/overview").json()
    assert o["confirmed_count"] == 0 and o["tests"] == []
    assert client.get("/users/999999/overview").status_code == 404


def test_chat_fallback_spans_reports_and_persists(client, user_id):
    _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2")
    _report(client, user_id, "Sample Collected on: 10/04/2026", "6.1")
    r = client.post(
        f"/users/{user_id}/chat", json={"question": "Show my HbA1c", "language": "en"}
    ).json()
    assert r["source"] == "fallback"
    assert "7.2" in r["answer"] and "6.1" in r["answer"]  # both dates, from history

    msgs = client.get(f"/users/{user_id}/chat").json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert client.delete(f"/users/{user_id}/chat").status_code == 204
    assert client.get(f"/users/{user_id}/chat").json() == []


def test_chat_not_in_reports(client, user_id):
    _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2")
    r = client.post(
        f"/users/{user_id}/chat", json={"question": "What is my cholesterol?", "language": "en"}
    ).json()
    assert "not provided in your report" in r["answer"]


def test_chat_without_reports(client, user_id):
    r = client.post(f"/users/{user_id}/chat", json={"question": "hi", "language": "en"}).json()
    assert "not provided" in r["answer"]


def test_chat_llm_answer_validated_and_uses_history(client, user_id, monkeypatch):
    _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2")
    seen = {}

    def fake(prompt):
        seen["prompt"] = prompt
        return "Your HbA1c was 7.2 in the report dated 2026-01-10."

    monkeypatch.setattr(llm_service, "_call_gemini", fake)
    r = client.post(f"/users/{user_id}/chat", json={"question": "HbA1c?", "language": "en"}).json()
    assert r["source"] == "ai" and "7.2" in r["answer"]
    assert "2026-01-10" in seen["prompt"]

    # invented number or a diagnosis is rejected and replaced by the deterministic answer
    monkeypatch.setattr(llm_service, "_call_gemini", lambda p: "You have diabetes, HbA1c 9.9")
    r = client.post(f"/users/{user_id}/chat", json={"question": "HbA1c?", "language": "en"}).json()
    assert r["source"] == "fallback" and "9.9" not in r["answer"]


def test_chat_asks_to_confirm_when_only_unconfirmed_reports(client, user_id):
    from backend.database.db import SessionLocal
    from backend.database.models import Report

    body = _report(client, user_id, "Sample Collected on: 10/01/2026", "7.2")
    with SessionLocal() as db:
        db.get(Report, body["report_id"]).verified = False
        db.commit()
    r = client.post(f"/users/{user_id}/chat", json={"question": "HbA1c?", "language": "en"}).json()
    assert "confirm" in r["answer"].lower() and "7.2" not in r["answer"]
