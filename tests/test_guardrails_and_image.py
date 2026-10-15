import cv2
import numpy as np

from backend.utils.guardrails import scrub_pii, validate_output
from backend.utils.image_proc import _rotate, estimate_skew, preprocess

CONTEXT = '[{"test": "HbA1c", "value": 7.2, "unit": "%", "reference_range": "4-5.6"}]'


def test_clean_output_passes():
    out = "Your HbA1c is 7.2%, above the reference range of 4-5.6 shown in the report."
    assert validate_output(out, CONTEXT) == []


def test_disease_name_rejected():
    assert validate_output("This suggests diabetes.", CONTEXT)
    assert validate_output("आपको मधुमेह है", CONTEXT)


def test_diagnostic_phrasing_rejected():
    assert validate_output("You have a problem.", CONTEXT)


def test_invented_number_rejected():
    problems = validate_output("Your HbA1c is 8.9%.", CONTEXT)
    assert any("numbers" in p for p in problems)


def test_indic_digits_normalised():
    assert validate_output("आपका HbA1c ७.२ है", CONTEXT) == []


def test_list_numbering_allowed_up_to_count():
    assert validate_output("1. HbA1c 7.2", CONTEXT, extra_allowed=1) == []
    assert validate_output("2. something", CONTEXT, extra_allowed=1)


def test_scrub_pii():
    s = scrub_pii("Patient: Ravi Kumar call 9876543210 or ravi@example.com")
    assert "Ravi" not in s and "9876543210" not in s and "@" not in s
    assert scrub_pii("What is my HbA1c? Is 7.2 high?") == "What is my HbA1c? Is 7.2 high?"


def _page_with_rows() -> np.ndarray:
    page = np.full((900, 700), 255, np.uint8)
    for y in range(80, 820, 40):
        cv2.rectangle(page, (60, y), (640, y + 14), 0, -1)
    return page


def test_deskew_recovers_skewed_text():
    page = _page_with_rows()
    skewed = _rotate(page, 4.0, 255)
    angle = estimate_skew(cv2.bitwise_not(skewed))
    assert abs(angle + 4.0) <= 0.5  # estimate undoes the skew
    fixed = _rotate(skewed, angle, 255)
    assert abs(estimate_skew(cv2.bitwise_not(fixed))) <= 0.5


def test_preprocess_outputs_binary():
    bgr = cv2.cvtColor(_page_with_rows(), cv2.COLOR_GRAY2BGR)
    out = preprocess(bgr)
    assert out.ndim == 2
    assert set(np.unique(out)) <= {0, 255}
