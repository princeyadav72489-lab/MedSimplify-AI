# MedSimplify AI: Test Report

## Latest automated run

Command: `uv run pytest -q` in the project folder. Observed result when this document was written:
**71 passed, 1 warning** (the warning is a third-party deprecation notice from the test client). Linting with
`uv run ruff check .` is clean. Run both again before submission and update these lines if the numbers change.

Test files: `tests/test_parser.py`, `tests/test_api.py`, `tests/test_guardrails_and_image.py`,
`tests/test_handwritten.py`, `tests/test_retry.py`, `tests/test_history_chat.py`. API tests use FastAPI's `TestClient` with PDFs generated in the
test (`make_pdf` in `tests/conftest.py`) and run with no Gemini key, so the template path is the default; the AI path is
tested by replacing `llm_service._call_gemini` with fixed outputs.

**Status legend:** *Automated* = a pytest function checks this behaviour. *Partly automated* = the logic is tested but
a part needs a manual run. *Manual* = no automated test; the steps to check it are given.

## Test cases from the project guide (section P)

| ID | Feature | Test input | Expected output | Automated tests | Status |
|---|---|---|---|---|---|
| TC-01 | Upload | Valid PDF report | HTTP 200, `report_id` returned | `test_api.py::test_full_flow_without_llm_key` (generated PDF, small) | Partly automated: the 3 MB size is not used; also run once manually with a real 3 MB PDF |
| TC-02 | Upload validation | `malicious.exe`, fake PDF, unknown user, oversize | HTTP 400 "Invalid file format"; 413 for oversize; 404 unknown user | `test_api.py::test_upload_rejects_bad_files`, `test_api.py::test_upload_rejects_oversize`, `test_handwritten.py::test_webp_accepted_and_bad_webp_rejected` | Automated |
| TC-03 | PDF text extract | Text-based PDF | Clean text through PyMuPDF; rows parsed | `test_api.py::test_full_flow_without_llm_key` (parses HbA1c, Hemoglobin, LDL rows from a generated text PDF); `test_handwritten.py::test_ocr_read_requires_verification_but_text_pdf_does_not` (text PDF is verified automatically) | Automated |
| TC-04 | OCR processing | Scanned image | Preprocessed image, text extracted by the OCR engine | Preprocessing: `test_guardrails_and_image.py::test_deskew_recovers_skewed_text`, `test_preprocess_outputs_binary`, `test_handwritten.py::test_preprocess_handles_uneven_lighting`. Verification gate: `test_ocr_read_requires_verification_but_text_pdf_does_not` (OCR call replaced by a stub) | Partly automated. The OCR engine itself (RapidOCR) is not run in the suite. Manual: upload a clear scanned report image and check that rows appear in the unverified table, then confirm |
| TC-05 | Parsing regex | `HbA1c 7.2 % 4.0-5.6` | Test HbA1c, value 7.2, unit %, min 4.0, max 5.6 | `test_parser.py::test_guide_sample_line`, `test_line_variants` (8 variants), `test_non_lab_lines_rejected`, `test_parse_report_dedupes`, `test_date_detection` | Automated |
| TC-06 | Range analysis | 7.2 vs 4.0-5.6 | Above Reference Range | `test_parser.py::test_range_analysis`, `test_range_text`; `test_api.py::test_full_flow_without_llm_key` (HbA1c above, Hemoglobin within) | Automated |
| TC-07 | LLM explanation | Structured HbA1c 7.2 % | Simple explanation with no disease name | `test_api.py::test_safe_llm_output_used_and_cached`, `test_llm_output_failing_guardrails_falls_back`; `test_guardrails_and_image.py::test_clean_output_passes`, `test_disease_name_rejected`, `test_diagnostic_phrasing_rejected`, `test_invented_number_rejected` | Automated with a stubbed model. Manual: one run with a real Gemini key and check the text |
| TC-08 | Grounded Q&A | "What is my HbA1c?" | Answer contains 7.2 | `test_api.py::test_grounded_qa` (the question is answered from the stored rows, no key set) | Automated (template path). Manual: ask the same with a real key |
| TC-09 | Q&A hallucination | "What is my cholesterol total?" (not in report) | "This information is not provided in your report." | `test_api.py::test_grounded_qa` (miss case) | Automated |
| TC-10 | Multilingual | Language = Hindi / Marathi | Localised text, numbers unchanged | `test_api.py::test_multilingual_fallback_keeps_numbers` (hi and mr; checks 7.2 and 4-5.6 present and text localised); `test_guardrails_and_image.py::test_indic_digits_normalised` | Partly automated: the template path is tested; the live model's Hindi/Marathi output is not. Manual: switch language with a real key and read the result |
| TC-11 | Trend charting | 3 reports for HbA1c | Line chart with 3 points | `test_api.py::test_history_and_trend` (history order, tests list, series values 6.1, 6.8, 7.2 in date order) | Partly automated: the data is tested; the Plotly chart is not rendered in a test. Manual: open Trends with 3 reports and count points |
| TC-12 | API security | Inspect the client | API key not present on the client side | None. The key is read only in `backend/config.py` from `.env`; the front end (`frontend/api.py`) only calls the backend URL | Manual. Steps: search `frontend/` for `GEMINI` (should find nothing); open the browser developer tools and check that no request or page source contains the key; confirm `.env` is listed in `.gitignore` |

## Additional automated tests beyond the guide

| Area | Tests |
|---|---|
| Handwriting consent and flow | `test_handwritten_requires_consent`, `test_handwritten_flow_requires_verification`, `test_no_api_key_gives_clear_503`, `test_raw_file_deleted_after_vision_read` |
| Vision response cleaning | `test_parse_response_cleans_rows`, `test_parse_response_valid_date`, `test_parse_response_rejects_garbage`, `test_prepare_for_vision_downscales_and_returns_jpeg` |
| Edit and re-tag | `test_edit_results_recomputes_status`, `test_empty_parse_returns_notice` |
| PII scrubbing | `test_scrub_pii` |
| Retry and model fallback | `test_retries_transient_then_succeeds`, `test_gives_up_after_attempts`, `test_fallback_moves_to_next_model`, `test_fallback_raises_last_error_when_all_fail`, `test_fallback_does_not_mask_real_errors`, `test_model_chain_dedupes_primary`, `test_non_transient_not_retried` |
| Database migration | `test_migrate_adds_missing_columns` |

## Short summary, client history overview and history chatbot (`tests/test_history_chat.py`)

| Area | Tests |
|---|---|
| Short summary counts and flagged tests, localised | `test_report_short_summary_counts_and_flags`, `test_short_summary_localised` |
| History overview (latest vs previous, direction, summary text, empty user, unknown user) | `test_overview_compares_latest_with_previous`, `test_overview_empty_user` |
| Chatbot over all reports, stored messages, clear | `test_chat_fallback_spans_reports_and_persists`, `test_chat_not_in_reports`, `test_chat_without_reports` |
| Chatbot AI path uses report dates in the prompt; invented numbers and diagnoses are rejected | `test_chat_llm_answer_validated_and_uses_history` |

The Streamlit pages for these features are checked manually: open the History tab and the Chatbot tab with "All my
reports" selected.

## Parsing accuracy benchmark

Not part of pytest. `uv run python -m scripts.accuracy` generates synthetic reports with known answers and prints the
results; they are discussed in `docs/ACCURACY.md`.

## Known gaps (honest limits of the testing)

- No test runs the real OCR engine or a real Gemini call (they need models or a key); these are manual checks.
- The parser has been tested on synthetic report lines and generated PDFs, not on a large set of real laboratory
  reports. See `docs/ACCURACY.md` for what was measured.
- No automated browser (UI) test exists; the interface was checked manually.
