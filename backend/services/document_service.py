from pathlib import Path

from backend.services.ocr_service import ocr_image_bytes
from backend.services.pdf_service import extract_pdf_text


def extract_text(path: Path) -> tuple[str, bool]:
    """Return (plain text, used_ocr) for an uploaded PDF or image."""
    if path.suffix.lower() == ".pdf":
        return extract_pdf_text(path)
    return ocr_image_bytes(path.read_bytes()), True
