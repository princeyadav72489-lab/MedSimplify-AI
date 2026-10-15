"""Create sample lab reports that work with MedSimplify AI.

Run: uv run python -m scripts.make_samples
Writes to docs/sample_reports/: two text PDFs (different dates, for history/trends/chat) and a
PNG image of one report (for the OCR path). All data is fictional.
"""

from pathlib import Path

import cv2
import numpy as np
import pymupdf

OUT = Path(__file__).resolve().parent.parent / "docs" / "sample_reports"

ROWS_JAN = [
    ("Hemoglobin", "13.2", "g/dL", "13.0 - 17.0"),
    ("HbA1c", "7.2", "%", "4.0 - 5.6"),
    ("Glucose Fasting", "126", "mg/dL", "70 - 99"),
    ("Total Cholesterol", "212", "mg/dL", "< 200"),
    ("LDL Cholesterol", "160", "mg/dL", "< 100"),
    ("HDL Cholesterol", "38", "mg/dL", "40 - 60"),
    ("Triglycerides", "180", "mg/dL", "< 150"),
    ("TSH", "3.1", "uIU/mL", "0.4 - 4.0"),
    ("Creatinine", "0.9", "mg/dL", "0.7 - 1.3"),
    ("SGPT", "52", "U/L", "< 45"),
]
ROWS_JUN = [
    ("Hemoglobin", "13.8", "g/dL", "13.0 - 17.0"),
    ("HbA1c", "6.4", "%", "4.0 - 5.6"),
    ("Glucose Fasting", "104", "mg/dL", "70 - 99"),
    ("Total Cholesterol", "188", "mg/dL", "< 200"),
    ("LDL Cholesterol", "118", "mg/dL", "< 100"),
    ("HDL Cholesterol", "42", "mg/dL", "40 - 60"),
    ("Triglycerides", "142", "mg/dL", "< 150"),
    ("TSH", "2.8", "uIU/mL", "0.4 - 4.0"),
    ("Creatinine", "0.9", "mg/dL", "0.7 - 1.3"),
    ("SGPT", "41", "U/L", "< 45"),
]


def lines_for(date: str, rows: list[tuple[str, str, str, str]]) -> list[str]:
    head = [
        "CITY DIAGNOSTIC LAB (sample, fictional)",
        f"Sample Collected on: {date}",
        "",
        "Test Name                Value   Unit      Reference Range",
    ]
    return head + [f"{n:<24} {v:<7} {u:<9} {r}" for n, v, u, r in rows]


def write_pdf(path: Path, lines: list[str]) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((50, 80 + i * 22), line, fontname="cour", fontsize=10.5)
    doc.save(path)
    doc.close()


def write_png(path: Path, lines: list[str]) -> None:
    img = np.full((70 + 46 * len(lines), 1150, 3), 255, np.uint8)
    for i, line in enumerate(lines):
        cv2.putText(img, line, (30, 55 + i * 46), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 20, 20), 2)
    cv2.imwrite(str(path), img)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jan = lines_for("10/01/2026", ROWS_JAN)
    jun = lines_for("15/06/2026", ROWS_JUN)
    write_pdf(OUT / "sample_report_jan_2026.pdf", jan)
    write_pdf(OUT / "sample_report_jun_2026.pdf", jun)
    write_png(OUT / "sample_scan_jan_2026.png", [ln for ln in jan if ln.strip()])
    print("written to", OUT)


if __name__ == "__main__":
    main()
