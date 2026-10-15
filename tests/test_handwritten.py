import json
from datetime import date

import cv2
import numpy as np
import pytest
from sqlalchemy import create_engine, inspect, text

from backend.database.db import _migrate
from backend.services import vision_service
from backend.utils.image_proc import prepare_for_vision, preprocess


def _png(w=400, h=300) -> bytes:
    img = np.full((h, w, 3), 255, np.uint8)
    cv2.putText(img, "SGPT 40", (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
    return cv2.imencode(".png", img)[1].tobytes()


def _webp() -> bytes:
    ok, buf = cv2.imencode(".webp", np.full((200, 300, 3), 255, np.uint8))
    assert ok
    return buf.tobytes()


def _upload(client, user_id, data, name="note.png", mime="image/png", **form):
    return client.post(
        "/upload-report",
        data={"user_id": user_id, **form},
        files={"file": (name, data, mime)},
    )


VISION_JSON = json.dumps(
    {
        "report_date": "2024-10-09",
        "results": [
            {"test_name": "SGPT", "value": 40, "unit": None, "ref_min": None, "ref_max": None},
            {"test_name": "TSH", "value": 3.1, "unit": "uIU/mL", "ref_min": 0.4, "ref_max": 4.0},
        ],
    }
)


# ---------- upload ----------


def test_webp_accepted_and_bad_webp_rejected(client, user_id):
    assert _upload(client, user_id, _webp(), "scan.webp", "image/webp").status_code == 200
    # PNG bytes pretending to be WebP
    assert _upload(client, user_id, _png(), "scan.webp", "image/webp").status_code == 400


def test_handwritten_requires_consent(client, user_id):
    r = _upload(client, user_id, _png(), handwritten="true")
    assert r.status_code == 400 and "consent" in r.json()["detail"].lower()
    assert _upload(client, user_id, _png(), handwritten="true", consent="true").status_code == 200


# ---------- OCR'd printed reports also need confirmation ----------


def test_ocr_read_requires_verification_but_text_pdf_does_not(client, user_id, monkeypatch):
    from backend.services import document_service

    scanned = "HbA1c 72 % 4.0 - 5.6"  # OCR dropped the decimal point
    monkeypatch.setattr(document_service, "extract_text", lambda path: (scanned, True))
    rid = _upload(client, user_id, _png()).json()["report_id"]
    body = client.post("/analyze-report", json={"report_id": rid}).json()
    assert body["notice"] == "needs_verification"
    assert body["source"] == "printed" and body["verified"] is False
    assert body["summary_explanation"] == ""

    fixed = client.put(
        f"/report/{rid}/results",
        json={
            "results": [
                {
                    "test_name": "HbA1c",
                    "observed_value": 7.2,
                    "unit": "%",
                    "ref_min": 4.0,
                    "ref_max": 5.6,
                }
            ]
        },
    )
    assert fixed.json()["verified"] is True

    monkeypatch.setattr(document_service, "extract_text", lambda path: (scanned, False))
    rid2 = _upload(client, user_id, _png()).json()["report_id"]
    assert client.post("/analyze-report", json={"report_id": rid2}).json()["verified"] is True


# ---------- full handwritten flow ----------


def test_no_api_key_gives_clear_503(client, user_id):
    rid = _upload(client, user_id, _png(), handwritten="true", consent="true").json()["report_id"]
    r = client.post("/analyze-report", json={"report_id": rid})
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]


def test_handwritten_flow_requires_verification(client, user_id, monkeypatch):
    monkeypatch.setattr(vision_service, "_call_gemini_vision", lambda imgs: VISION_JSON)
    rid = _upload(client, user_id, _png(), handwritten="true", consent="true").json()["report_id"]

    body = client.post("/analyze-report", json={"report_id": rid}).json()
    assert body["notice"] == "needs_verification"
    assert body["source"] == "handwritten" and body["verified"] is False
    assert body["summary_explanation"] == ""  # withheld until confirmed
    assert body["report_date"] == "2024-10-09"
    by = {r["test_name"]: r for r in body["results"]}
    assert by["SGPT"]["status"] == "Unable to Determine"  # no range written, none invented
    assert by["TSH"]["status"] == "Within Reference Range"

    # Q&A locked, trends exclude it
    ans = client.post(f"/report/{rid}/ask", json={"question": "What is my TSH?"}).json()
    assert "confirm" in ans["answer"].lower()
    assert client.get("/reports/tests", params={"user_id": user_id}).json() == []

    # User confirms (with a correction) -> unlocked
    r = client.put(
        f"/report/{rid}/results",
        json={"results": [{"test_name": "SGPT", "observed_value": 49}]},
    )
    assert r.json()["verified"] is True
    body = client.post("/analyze-report", json={"report_id": rid}).json()
    assert body["notice"] is None and "49" in body["summary_explanation"]
    assert client.get("/reports/tests", params={"user_id": user_id}).json() == ["SGPT"]


def test_raw_file_deleted_after_vision_read(client, user_id, monkeypatch):
    from backend.config import get_settings

    monkeypatch.setattr(vision_service, "_call_gemini_vision", lambda imgs: VISION_JSON)
    before = set(get_settings().upload_dir.glob("*"))
    rid = _upload(client, user_id, _png(), handwritten="true", consent="true").json()["report_id"]
    client.post("/analyze-report", json={"report_id": rid})
    assert set(get_settings().upload_dir.glob("*")) == before


# ---------- vision response handling ----------


def test_parse_response_cleans_rows():
    raw = json.dumps(
        {
            "report_date": "2999-01-01",  # future -> ignored
            "results": [
                {"test_name": " Hb ", "value": 13},
                {"test_name": "Hb", "value": 13},  # duplicate
                {"test_name": "X", "value": 1e12},  # implausible
                {"test_name": "", "value": 5},  # nameless
                {"test_name": "Cr", "value": 0.9, "ref_min": 2, "ref_max": 1},  # inverted range
            ],
        }
    )
    out = vision_service._parse_response(raw)
    assert [r.test_name for r in out.results] == ["Hb", "Cr"]
    assert out.results[1].ref_min is None and out.results[1].ref_max is None
    assert out.report_date is None


def test_parse_response_valid_date():
    out = vision_service._parse_response(json.dumps({"report_date": "2024-10-09", "results": []}))
    assert out.report_date == date(2024, 10, 9)


@pytest.mark.parametrize("raw", ["not json", "[]", '{"results": [{"test_name": "A"}]}'])
def test_parse_response_rejects_garbage(raw):
    with pytest.raises(vision_service.VisionUnavailable):
        vision_service._parse_response(raw)


# ---------- image helpers ----------


def test_prepare_for_vision_downscales_and_returns_jpeg():
    big = np.full((3000, 2400, 3), 200, np.uint8)
    out = prepare_for_vision(big)
    assert out[:3] == b"\xff\xd8\xff"
    h, w = cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_COLOR).shape[:2]
    assert max(h, w) <= 2000


def test_preprocess_handles_uneven_lighting():
    # Left-to-right shadow gradient: a global Otsu threshold would blacken the dark side.
    page = np.tile(np.linspace(60, 230, 900, dtype=np.uint8), (700, 1))
    for y in range(80, 640, 40):
        cv2.rectangle(page, (60, y), (840, y + 8), 0, -1)
    out = preprocess(cv2.cvtColor(page, cv2.COLOR_GRAY2BGR))
    assert (out == 0).mean() < 0.35


# ---------- migration ----------


def test_migrate_adds_missing_columns(tmp_path):
    eng = create_engine(f"sqlite:///{(tmp_path / 'old.db').as_posix()}")
    with eng.begin() as c:
        c.execute(text("CREATE TABLE reports (report_id INTEGER PRIMARY KEY, file_name TEXT)"))
        c.execute(text("INSERT INTO reports (file_name) VALUES ('legacy.pdf')"))
    _migrate(eng)
    _migrate(eng)  # idempotent
    cols = {c["name"] for c in inspect(eng).get_columns("reports")}
    assert {"source", "verified"} <= cols
    with eng.connect() as c:
        row = c.execute(text("SELECT source, verified FROM reports")).one()
    assert tuple(row) == ("printed", 1)  # legacy rows stay trusted/printed
