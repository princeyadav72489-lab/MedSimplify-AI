"""Parsing accuracy on SYNTHETIC lab reports (ground truth known).

Run: uv run python -m scripts.accuracy
Paths measured: embedded-text PDF (PyMuPDF) and rendered images through RapidOCR under
clean / rotated / noisy / blurred / JPEG conditions. Real scans will score lower; this only
shows the pipeline's ceiling and where it degrades.
"""

import random
import sys
from dataclasses import dataclass

import cv2
import numpy as np
import pymupdf

from backend.services.ocr_service import ocr_image_bytes
from backend.services.parser_service import parse_report


@dataclass(frozen=True)
class Row:
    name: str
    value: float
    unit: str
    lo: float | None
    hi: float | None

    def line(self, style: int) -> str:
        rng = (
            f"{self.lo:g} - {self.hi:g}" if self.lo is not None and self.hi is not None
            else f"< {self.hi:g}" if self.hi is not None else f"> {self.lo:g}"
        )  # fmt: skip
        out = (self.lo is not None and self.value < self.lo) or (
            self.hi is not None and self.value > self.hi
        )
        flag = (
            " H" if out and self.hi is not None and self.value > self.hi else (" L" if out else "")
        )
        if style == 0:
            return f"{self.name} {self.value:g} {self.unit} {rng}"
        if style == 1:
            return f"{self.name} {self.value:g}{flag} {self.unit} {rng}"
        return f"{self.name}   {self.value:g}   {self.unit}   {rng}"


PANEL = [
    Row("Hemoglobin", 13.5, "g/dL", 13.0, 17.0),
    Row("HbA1c", 7.2, "%", 4.0, 5.6),
    Row("Glucose Fasting", 126, "mg/dL", 70, 99),
    Row("Total Cholesterol", 212, "mg/dL", None, 200),
    Row("LDL Cholesterol", 160, "mg/dL", None, 100),
    Row("HDL Cholesterol", 38, "mg/dL", 40, 60),
    Row("Triglycerides", 180, "mg/dL", None, 150),
    Row("TSH", 3.1, "uIU/mL", 0.4, 4.0),
    Row("Creatinine", 0.9, "mg/dL", 0.7, 1.3),
    Row("Urea", 28, "mg/dL", 15, 40),
    Row("SGPT", 72, "U/L", None, 45),
    Row("SGOT", 32, "U/L", None, 40),
    Row("Platelet Count", 242, "10^3/uL", 150, 410),
    Row("WBC", 7.8, "10^3/uL", 4.0, 11.0),
    Row("Vitamin D", 18.5, "ng/mL", 30, 100),
]
HEADER = ["Sample Collected on: 10/01/2026", "Test Name Value Unit Reference Range"]


def score(rows: list[Row], text: str) -> tuple[int, int, int, int]:
    """(found, value_ok, range_ok, spurious) against the ground truth."""
    parsed = {p.test_name.casefold(): p for p in parse_report(text)}
    found = value_ok = range_ok = 0
    for r in rows:
        p = parsed.get(r.name.casefold())
        if p is None:
            continue
        found += 1
        value_ok += abs(p.observed_value - r.value) < 1e-9
        range_ok += (p.ref_min, p.ref_max) == (r.lo, r.hi)
    truth = {r.name.casefold() for r in rows}
    return found, value_ok, range_ok, sum(1 for k in parsed if k not in truth)


def make_pdf(lines: list[str]) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((50, 80 + i * 22), line, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def pdf_text(data: bytes) -> str:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def render(lines: list[str], condition: str, rng: random.Random) -> bytes:
    h = 60 + 46 * len(lines)
    img = np.full((h, 1100, 3), 255, np.uint8)
    for i, line in enumerate(lines):
        cv2.putText(
            img,
            line,
            (30, 50 + i * 46),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (20, 20, 20),
            2,
            cv2.LINE_AA,
        )
    if condition == "rotated":
        m = cv2.getRotationMatrix2D((550, h / 2), rng.choice([-2.5, 2.5]), 1.0)
        img = cv2.warpAffine(img, m, (1100, h), borderValue=(255, 255, 255))
    elif condition == "noisy":
        noise = np.random.default_rng(1).normal(0, 18, img.shape)
        img = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    elif condition == "blurred":
        img = cv2.GaussianBlur(img, (5, 5), 1.4)
    quality = 35 if condition == "jpeg" else 92
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    assert ok
    return buf.tobytes()


def main() -> None:
    rng = random.Random(7)
    total = len(PANEL)
    results: list[tuple[str, int, int, int, int]] = []
    for style in (0, 1, 2):
        lines = HEADER + [r.line(style) for r in PANEL]
        results.append((f"text PDF, layout {style}", *score(PANEL, pdf_text(make_pdf(lines)))))
    for condition in ("clean", "rotated", "noisy", "blurred", "jpeg"):
        for style in (0, 1):
            lines = HEADER + [r.line(style) for r in PANEL]
            text = ocr_image_bytes(render(lines, condition, rng))
            results.append((f"OCR image, {condition}, layout {style}", *score(PANEL, text)))

    print(f"Ground truth: {total} rows per report (synthetic)\n")
    print("| Condition | Rows found | Value correct | Range correct | Spurious rows |")
    print("|---|---|---|---|---|")
    for name, f, v, r, s in results:
        print(f"| {name} | {f}/{total} | {v}/{total} | {r}/{total} | {s} |")
    for label, sel in (
        ("text PDF", lambda n: n.startswith("text")),
        ("OCR image", lambda n: n.startswith("OCR")),
    ):
        rows = [x for x in results if sel(x[0])]
        n = len(rows) * total
        print(
            f"\n{label}: found {sum(x[1] for x in rows) / n:.1%}, "
            f"value correct {sum(x[2] for x in rows) / n:.1%}, "
            f"range correct {sum(x[3] for x in rows) / n:.1%}"
        )


if __name__ == "__main__":
    sys.exit(main())
