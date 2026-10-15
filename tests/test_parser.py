from datetime import date

import pytest

from backend.services.parser_service import detect_report_date, parse_line, parse_report
from backend.services.range_service import ABOVE, BELOW, UNKNOWN, WITHIN, analyze_range, range_text


def test_guide_sample_line():
    r = parse_line("HbA1c 7.2 % 4.0 - 5.6")
    assert (r.test_name, r.observed_value, r.unit, r.ref_min, r.ref_max) == (
        "HbA1c", 7.2, "%", 4.0, 5.6,
    )  # fmt: skip


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Hemoglobin 13.5 g/dL 13.0 - 17.0", ("Hemoglobin", 13.5, "g/dL", 13.0, 17.0)),
        ("Vitamin B12 250 pg/mL 200 – 900", ("Vitamin B12", 250.0, "pg/mL", 200.0, 900.0)),
        (
            "Platelet Count 250,000 /cumm 150,000 - 410,000",
            ("Platelet Count", 250000.0, "/cumm", 150000.0, 410000.0),
        ),
        ("LDL Cholesterol 160 H mg/dL < 100", ("LDL Cholesterol", 160.0, "mg/dL", None, 100.0)),
        ("HDL Cholesterol 38 L mg/dL > 40", ("HDL Cholesterol", 38.0, "mg/dL", 40.0, None)),
        ("TSH 2.5 uIU/mL (0.4-4.0)", ("TSH", 2.5, "uIU/mL", 0.4, 4.0)),
        ("A/G Ratio 1.2 1.0 - 2.1", ("A/G Ratio", 1.2, None, 1.0, 2.1)),
        ("Neutrophils 60 % 40 - 80", ("Neutrophils", 60.0, "%", 40.0, 80.0)),
    ],
)
def test_line_variants(line, expected):
    r = parse_line(line)
    assert r is not None
    assert (r.test_name, r.observed_value, r.unit, r.ref_min, r.ref_max) == expected


@pytest.mark.parametrize(
    "line",
    [
        "",
        "Complete Blood Count",
        "Test Name Value Unit Reference Range",
        "Page 1 of 3",
        "Patient Age 45 years 18 - 60",
        "Result: Negative",
    ],
)
def test_non_lab_lines_rejected(line):
    assert parse_line(line) is None


def test_parse_report_dedupes():
    text = "HbA1c 7.2 % 4.0 - 5.6\nHbA1c 7.2 % 4.0 - 5.6\nGlucose 99 mg/dL 70 - 100"
    assert [r.test_name for r in parse_report(text)] == ["HbA1c", "Glucose"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Collected on: 10/01/2026", date(2026, 1, 10)),
        ("Report Date : 05-Mar-2025", date(2025, 3, 5)),
        ("Sample Collection Date 2024-11-02", date(2024, 11, 2)),
        ("Date of birth 01/01/1990", None),
    ],
)
def test_date_detection(text, expected):
    assert detect_report_date(text) == expected


def test_range_analysis():
    assert analyze_range(7.2, 4.0, 5.6) == ABOVE
    assert analyze_range(3.0, 4.0, 5.6) == BELOW
    assert analyze_range(5.0, 4.0, 5.6) == WITHIN
    assert analyze_range(4.0, 4.0, 5.6) == WITHIN  # bounds inclusive
    assert analyze_range(5.0, None, None) == UNKNOWN
    assert analyze_range(120, None, 100) == ABOVE  # one-sided
    assert analyze_range(30, 40, None) == BELOW


def test_range_text():
    assert range_text(4.0, 5.6) == "4-5.6"
    assert range_text(None, 100) == "< 100"
    assert range_text(40, None) == "> 40"
    assert range_text(None, None) == ""
