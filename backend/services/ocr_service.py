import os
from pathlib import Path

import pytesseract

from backend.config import get_settings
from backend.utils.image_proc import decode_image, preprocess

_WINDOWS_DEFAULT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


class OCRUnavailable(RuntimeError):
    """Tesseract binary is not installed / not found."""


def _configure() -> None:
    cmd = get_settings().tesseract_cmd
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    elif os.name == "nt" and _WINDOWS_DEFAULT.exists():
        pytesseract.pytesseract.tesseract_cmd = str(_WINDOWS_DEFAULT)


def ocr_image_bytes(data: bytes) -> str:
    """Preprocess an encoded image (PNG/JPEG bytes) and run Tesseract on it."""
    processed = preprocess(decode_image(data))
    _configure()
    try:
        return pytesseract.image_to_string(processed, lang="eng", config="--psm 6")
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRUnavailable(
            "Tesseract OCR is not installed. Install it (winget install UB-Mannheim.TesseractOCR) "
            "or set TESSERACT_CMD in .env."
        ) from exc
