import pytest

from backend.services import llm_service
from backend.services.range_service import ABOVE, WITHIN
from tests.conftest import make_pdf

REPORT_LINES = [
    "Sample Collected on: 10/01/2026",
    "Test Name Value Unit Reference Range",
    "HbA1c 7.2 % 4.0 - 5.6",
    "Hemoglobin 13.5 g/dL 13.0 - 17.0",
    "LDL Cholesterol 160 mg/dL < 100",
]


def _upload(client, user_id, data: bytes, name="lab.pdf", mime="application/pdf"):
    return client.post(
        "/upload-report", data={"user_id": user_id}, files={"file": (name, data, mime)}
    )


def test_full_flow_without_llm_key(client, user_id):
    r = _upload(client, user_id, make_pdf(REPORT_LINES))
    assert r.status_code == 200
    report_id = r.json()["report_id"]

    r = client.post("/analyze-report", json={"report_id": report_id, "language": "en"})
    assert r.status_code == 200
    body = r.json()
    by_name = {x["test_name"]: x for x in body["results"]}
    assert by_name["HbA1c"]["status"] == ABOVE
    assert by_name["Hemoglobin"]["status"] == WITHIN
    assert by_name["LDL Cholesterol"]["ref_max"] == 100.0
    assert body["report_date"] == "2026-01-10"
    assert body["explanation_source"] == "fallback"
    assert "7.2" in body["summary_explanation"]
    assert "healthcare professional" in body["summary_explanation"]

    # Raw upload removed after parsing.
    assert client.get(f"/report/{report_id}").json()["results"]


@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_multilingual_fallback_keeps_numbers(client, user_id, lang):
    report_id = _upload(client, user_id, make_pdf(REPORT_LINES)).json()["report_id"]
    body = client.post("/analyze-report", json={"report_id": report_id, "language": lang}).json()
    assert "7.2" in body["summary_explanation"]
    assert "4-5.6" in body["summary_explanation"]
    assert "reference" not in body["summary_explanation"].lower()  # localised, not English


def test_upload_rejects_bad_files(client, user_id):
    assert (
        _upload(
            client, user_id, b"MZ\x90\x00", "malicious.exe", "application/x-msdownload"
        ).status_code
        == 400
    )
    assert _upload(client, user_id, b"not really a pdf", "fake.pdf").status_code == 400
    assert _upload(client, 9999, make_pdf(REPORT_LINES)).status_code == 404


def test_upload_rejects_oversize(client, user_id, monkeypatch):
    from backend.config import get_settings

    monkeypatch.setattr(get_settings(), "max_upload_mb", 0)
    assert _upload(client, user_id, make_pdf(REPORT_LINES)).status_code == 413


def test_grounded_qa(client, user_id):
    report_id = _upload(client, user_id, make_pdf(REPORT_LINES)).json()["report_id"]
    client.post("/analyze-report", json={"report_id": report_id})

    hit = client.post(f"/report/{report_id}/ask", json={"question": "What is my HbA1c?"}).json()
    assert "7.2" in hit["answer"]

    miss = client.post(
        f"/report/{report_id}/ask", json={"question": "What is my cholesterol total?"}
    ).json()
    assert miss["answer"] == "This information is not provided in your report."


def test_llm_output_failing_guardrails_falls_back(client, user_id, monkeypatch):
    monkeypatch.setattr(llm_service, "_call_gemini", lambda prompt: "You have diabetes, HbA1c 9.9")
    report_id = _upload(client, user_id, make_pdf(REPORT_LINES)).json()["report_id"]
    body = client.post("/analyze-report", json={"report_id": report_id}).json()
    assert body["explanation_source"] == "fallback"
    assert "diabetes" not in body["summary_explanation"].lower()


def test_safe_llm_output_used_and_cached(client, user_id, monkeypatch):
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return "Your HbA1c of 7.2% is above the reference range of 4-5.6 shown in the report."

    monkeypatch.setattr(llm_service, "_call_gemini", fake)
    report_id = _upload(client, user_id, make_pdf(REPORT_LINES)).json()["report_id"]
    first = client.post("/analyze-report", json={"report_id": report_id}).json()
    client.post("/analyze-report", json={"report_id": report_id})
    assert first["explanation_source"] == "ai"
    assert len(calls) == 1  # second call served from cache


def test_edit_results_recomputes_status(client, user_id):
    report_id = _upload(client, user_id, make_pdf(REPORT_LINES)).json()["report_id"]
    client.post("/analyze-report", json={"report_id": report_id})
    r = client.put(
        f"/report/{report_id}/results",
        json={
            "results": [
                {
                    "test_name": "HbA1c",
                    "observed_value": 5.0,
                    "unit": "%",
                    "ref_min": 4.0,
                    "ref_max": 5.6,
                }
            ],
            "report_date": "2025-06-01",
        },
    )
    assert r.status_code == 200
    assert r.json()["results"][0]["status"] == WITHIN


def test_empty_parse_returns_notice(client, user_id):
    report_id = _upload(
        client, user_id, make_pdf(["Nothing useful in this report at all."])
    ).json()["report_id"]
    body = client.post("/analyze-report", json={"report_id": report_id}).json()
    assert body["results"] == [] and body["notice"] == "no_values_detected"


def test_history_and_trend(client, user_id):
    for date_, val in (("2025-01-10", "6.1"), ("2025-07-10", "6.8"), ("2026-01-10", "7.2")):
        pdf = make_pdf(
            [f"Collected on: {date_[8:]}/{date_[5:7]}/{date_[:4]}", f"HbA1c {val} % 4.0 - 5.6"]
        )
        rid = _upload(client, user_id, pdf).json()["report_id"]
        client.post("/analyze-report", json={"report_id": rid})

    hist = client.get("/reports/history", params={"user_id": user_id}).json()
    assert [h["date"] for h in hist] == ["2026-01-10", "2025-07-10", "2025-01-10"]

    assert client.get("/reports/tests", params={"user_id": user_id}).json() == ["HbA1c"]

    series = client.get(
        "/reports/comparison", params={"user_id": user_id, "test_name": "hba1c"}
    ).json()["series"]
    assert [p["value"] for p in series] == [6.1, 6.8, 7.2]
    assert [p["date"] for p in series] == ["2025-01-10", "2025-07-10", "2026-01-10"]
