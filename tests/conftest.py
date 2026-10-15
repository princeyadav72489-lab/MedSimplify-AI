import os
import tempfile
from pathlib import Path

# Must be set before any backend module reads settings.
_TMP = Path(tempfile.mkdtemp(prefix="medsimplify-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["GEMINI_API_KEY"] = ""

import pymupdf  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def user_id(client, request):
    email = f"{request.node.name}@example.com".replace("[", "").replace("]", "")
    r = client.post("/users", json={"full_name": "Test User", "email": email})
    return r.json()["user_id"]


def make_pdf(lines: list[str]) -> bytes:
    """Text PDF with one table-like row per line."""
    doc = pymupdf.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((50, 80 + i * 22), line, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data
