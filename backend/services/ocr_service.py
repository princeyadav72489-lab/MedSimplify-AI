"""OCR for scanned reports.

Primary engine: RapidOCR (ONNX models bundled in the pip wheel, no system install needed).
Fallback: Tesseract, only if its binary is present. Both feed the same line-based parser.
"""

import logging
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from backend.config import get_settings
from backend.utils.image_proc import decode_image, preprocess

log = logging.getLogger(__name__)

_WINDOWS_DEFAULT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


class OCRUnavailable(RuntimeError):
    """No OCR engine could be loaded."""


@lru_cache
def _rapid_engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def _lines_from_boxes(items) -> str:
    """Rebuild reading-order text lines from (box, text, score) detections."""
    boxes = []
    for box, text, _score in items:
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        boxes.append((sum(ys) / 4, max(ys) - min(ys), min(xs), text))
    boxes.sort(key=lambda b: b[0])
    lines: list[list[tuple[float, str]]] = []
    centres: list[float] = []
    heights: list[float] = []
    for cy, h, x, text in boxes:
        if lines and abs(cy - centres[-1]) <= 0.6 * max(h, heights[-1]):
            lines[-1].append((x, text))
            centres[-1] = (centres[-1] + cy) / 2
            heights[-1] = max(heights[-1], h)
        else:
            lines.append([(x, text)])
            centres.append(cy)
            heights.append(h)
    return "\n".join("  ".join(t for _, t in sorted(line)) for line in lines)


def _ocr_rapid(data: bytes) -> str:
    img = decode_image(data)
    result, _ = _rapid_engine()(np.ascontiguousarray(img))
    return _lines_from_boxes(result or [])


def _ocr_tesseract(data: bytes) -> str:
    import pytesseract

    cmd = get_settings().tesseract_cmd
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    elif os.name == "nt" and _WINDOWS_DEFAULT.exists():
        pytesseract.pytesseract.tesseract_cmd = str(_WINDOWS_DEFAULT)
    return pytesseract.image_to_string(preprocess(decode_image(data)), lang="eng", config="--psm 6")


def ocr_image_bytes(data: bytes) -> str:
    """OCR an encoded image (PNG/JPEG bytes): RapidOCR first, Tesseract if that is unusable."""
    try:
        return _ocr_rapid(data)
    except ImportError as exc:
        log.warning("RapidOCR not installed, trying Tesseract: %s", exc)
    except Exception as exc:  # model load / runtime failure; do not take the app down
        log.warning("RapidOCR failed, trying Tesseract: %s", exc)
    try:
        return _ocr_tesseract(data)
    except Exception as exc:
        raise OCRUnavailable(
            "No OCR engine available. Run `uv sync` to install RapidOCR "
            "(or install Tesseract and set TESSERACT_CMD in .env)."
        ) from exc
