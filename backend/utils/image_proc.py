"""OpenCV preprocessing for OCR: grayscale -> blur -> Otsu binarisation -> deskew."""

import cv2
import numpy as np

_MAX_SKEW_DEG = 10.0
_MAX_INK_RATIO = 0.35  # printed text covers well under a third of a page
_VISION_MAX_SIDE = 2000


def decode_image(data: bytes) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image data")
    return img


def _rotate(img: np.ndarray, angle: float, border: int) -> np.ndarray:
    h, w = img.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(
        img, matrix, (w, h), flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT, borderValue=border,
    )  # fmt: skip


def estimate_skew(ink: np.ndarray) -> float:
    """Angle (degrees) to rotate `ink` (text=255 on 0) so text rows are horizontal.

    Projection-profile search: straight rows give the sharpest row-sum histogram.
    """
    scale = min(1.0, 800 / max(ink.shape[:2]))
    small = cv2.resize(ink, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    def score(angle: float) -> float:
        return float(np.var(_rotate(small, angle, 0).sum(axis=1, dtype=np.float64)))

    coarse = max(np.arange(-_MAX_SKEW_DEG, _MAX_SKEW_DEG + 0.01, 0.5), key=score)
    fine = max(np.arange(coarse - 0.5, coarse + 0.51, 0.1), key=score)
    return float(fine)


def deskew(binary: np.ndarray) -> np.ndarray:
    """Straighten a binarised page (black text on white)."""
    angle = estimate_skew(cv2.bitwise_not(binary))
    if abs(angle) < 0.2:
        return binary
    return _rotate(binary, angle, 255)


def preprocess(img: np.ndarray) -> np.ndarray:
    """Return a clean black-on-white binary image ready for Tesseract."""
    if img.shape[1] < 1000:  # tiny scans OCR poorly; upscale
        img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if (binary == 0).mean() > _MAX_INK_RATIO:
        # A single global threshold turned shadows/uneven light into black blobs (typical for
        # phone photos); fall back to a locally adaptive threshold on a contrast-equalised image.
        equalised = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(blurred)
        binary = cv2.adaptiveThreshold(
            equalised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 41, 15
        )
    return deskew(binary)


def prepare_for_vision(img: np.ndarray, max_side: int = _VISION_MAX_SIDE) -> bytes:
    """Downscale and re-encode as JPEG. Re-encoding also drops EXIF metadata (e.g. GPS)."""
    scale = min(1.0, max_side / max(img.shape[:2]))
    if scale < 1.0:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not ok:
        raise ValueError("Could not encode image")
    return buf.tobytes()
