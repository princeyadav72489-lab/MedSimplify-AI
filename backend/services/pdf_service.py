"""Text extraction from PDFs with PyMuPDF; scanned pages fall back to OCR."""

from pathlib import Path
from statistics import median

import pymupdf

from backend.config import get_settings
from backend.services.ocr_service import ocr_image_bytes

_MIN_CHARS_PER_PAGE = 30  # below this a page is treated as a scan


def _page_lines(page: pymupdf.Page) -> str:
    """Rebuild visual lines from word boxes so table rows stay on one line."""
    words = page.get_text("words")
    if not words:
        return ""
    tol = max(2.0, 0.5 * median(w[3] - w[1] for w in words))
    words = sorted(words, key=lambda w: (w[1] + w[3]) / 2)

    lines: list[list[tuple]] = []
    anchor = None
    for w in words:
        ymid = (w[1] + w[3]) / 2
        if anchor is None or abs(ymid - anchor) > tol:
            lines.append([])
            anchor = ymid
        lines[-1].append(w)
    return "\n".join(" ".join(w[4] for w in sorted(line, key=lambda w: w[0])) for line in lines)


def extract_pdf_text(path: Path) -> tuple[str, bool]:
    """Return (text, used_ocr). OCR'd text can contain misread digits; embedded text cannot."""
    dpi = get_settings().ocr_dpi
    pages: list[str] = []
    used_ocr = False
    with pymupdf.open(path) as doc:
        for page in doc:
            text = _page_lines(page)
            if len(text.strip()) < _MIN_CHARS_PER_PAGE:
                text = ocr_image_bytes(page.get_pixmap(dpi=dpi).tobytes("png"))
                used_ocr = True
            pages.append(text)
    return "\n".join(pages), used_ocr
