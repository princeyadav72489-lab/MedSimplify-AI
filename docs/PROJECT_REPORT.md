# MedSimplify AI: AI-Based Medical Report Interpretation and Simplification System

**Project report (draft for the academic submission)**

> Fill in the title page, certificate, acknowledgements, names, guide, college and year before printing.
> Diagrams referred to in this report are in `docs/DIAGRAMS.md`. Test mapping is in `docs/TEST_REPORT.md`.
> Parsing accuracy results are in `docs/ACCURACY.md`.

---

## Title Page and Certificate

| | |
|---|---|
| Project title | AI-Based Medical Report Interpretation and Simplification System |
| Product name | MedSimplify AI |
| Submitted by | _(student names and roll numbers)_ |
| Guide | _(guide name)_ |
| Department / College / Year | _(fill in)_ |

_Certificate text and acknowledgements: add the college's standard format here._

---

## Abstract

Laboratory reports are written for clinicians. Patients see tables of abbreviations, numbers and reference
ranges, and often cannot tell whether a value is normal. Searching online or asking a general chatbot
can give alarming or invented answers. This project, **MedSimplify AI**, takes a lab report (PDF or image),
extracts every test with its value, unit and printed reference range, compares the value with that range,
and explains the result in plain English, Hindi or Marathi.

The system is strictly **non-diagnostic**. It only says whether a value is within, above or below the range
printed in the user's own report, and it never names a disease. The explanation and a question-answering
chatbot are produced by a large language model (Google Gemini) that sees only the structured, privacy-scrubbed
test data, and every answer is checked by guardrails (no disease names, no "you have..." phrasing, no number
that is not in the report). If the model is unavailable or breaks a rule, a deterministic template answer is shown.

The backend is built with FastAPI and SQLite. Text PDFs are read with PyMuPDF. Scanned documents are read with the
RapidOCR engine (Tesseract is kept as a fallback). A regular-expression parser builds the structured rows, a range
analyzer tags them, and Plotly charts show the history of each test. Handwritten doctor notes, which ordinary OCR
cannot read, can be read by a Gemini vision model, but only with explicit consent and only after the user confirms the
values. The system also keeps each client's history, shows a short summary of every report, compares the latest value of
each test with the previous one, and offers a chatbot that answers questions using all of the client's confirmed reports.

**Keywords:** medical report simplification, OCR, information extraction, large language model, guardrails,
multilingual, non-diagnostic, FastAPI, Streamlit.

---

## Table of Contents

1. Introduction
2. Literature Survey and Existing Systems
3. Proposed System
4. System Design and Architecture
5. Methodology and Implementation Details
6. Results and Discussion
7. System Testing and Validation
8. Limitations and Future Scope
9. Conclusion and References

**List of figures** (all in `docs/DIAGRAMS.md`): Fig. 1 System architecture; Fig. 2 DFD level 0; Fig. 3 DFD level 1;
Fig. 4 ER diagram; Fig. 5 Upload and analyze sequence; Fig. 6 Q&A and chatbot sequence; Fig. 7 Use cases;
Fig. 8 Handwriting and verification flow.

---

## Chapter 1: Introduction

### 1.1 Background and Context
A blood or urine test report lists parameters such as HbA1c, Mean Corpuscular Volume or SGPT, each with a measured
value, a unit and a reference range. The format differs between laboratories: some are tables, some are plain lines,
some are scanned images. Patients usually receive the report before they can speak to a doctor.

### 1.2 Motivation
- Many patients do not understand medical terms or what "reference range" means.
- Reports are mostly in technical English, which excludes people who read Hindi or Marathi more comfortably.
- Reports from different dates are separate files, so it is hard to see whether a value is improving.
- General-purpose AI tools can hallucinate, so a wrong number or a confident diagnosis can cause real harm.

### 1.3 Problem Statement
Non-medical users cannot easily interpret laboratory reports because of (1) technical terminology, (2) unclear
out-of-range values, (3) complex layouts, (4) no tracking over time, (5) a language barrier, and (6) the risk of
hallucinated or alarming answers from ungrounded AI tools.

### 1.4 Need for Automated Report Simplification
Manual explanation needs a doctor's time. A tool that works from the user's own report, stays inside its reference
ranges and refuses to diagnose can reduce confusion and help the user prepare better questions for the doctor.

### 1.5 Project Objectives
1. Accept a report as PDF or image (JPG, JPEG, PNG, WebP) and validate it.
2. Extract test name, observed value, unit and reference range for each line item.
3. Tag each value as Within, Above or Below the reference range, or "Unable to Determine".
4. Explain the results in simple English, Hindi and Marathi without changing any number.
5. Answer questions grounded only in the user's report, and say so when the answer is not in the report.
6. Store each client's history, show a short summary per report, show trends, and let a chatbot answer questions
   about the whole history.
7. Protect privacy: scrub personal data before any AI call, delete uploaded files after reading, keep the API key on
   the server.

### 1.6 Scope and Non-Diagnostic Constraints
The system **does not diagnose**, does not suggest treatment, and never invents a reference range. It only
compares numbers with the range printed in the same report. All screens show the academic disclaimer:
"MedSimplify AI is a college project for educational report interpretation only. It does not provide medical advice
or clinical diagnosis."

---

## Chapter 2: Literature Survey and Existing Systems

### 2.1 Review of Manual Medical Interpretation
Traditionally a doctor or lab technician explains the report. This is accurate but not always available, and the
explanation is not stored for later comparison.

### 2.2 Online Medical Knowledge Portals
Health websites explain individual tests in general terms. They do not read the user's own report, so the user must
find each test and match numbers by hand. Pages are mostly in English.

### 2.3 Generic Large Language Models and Hallucination Risks
General chatbots can explain lab values, but if the report is pasted in they may change numbers, assume ranges, or
name diseases. Retrieval or context grounding, explicit negative instructions and output checking are common ways to
reduce this risk. This project uses all three: the model only receives structured data from the report, the system
prompt forbids diagnosis, and the output is validated afterwards.

### 2.4 Document Processing and OCR Technologies
- **Text extraction from PDF:** libraries such as PyMuPDF read the text layer exactly, with no recognition errors.
- **OCR:** engines such as Tesseract [1] and neural engines such as RapidOCR (ONNX models for detection and
  recognition) convert images to text. Accuracy drops on blurred, skewed or low-contrast scans.
- **Image preprocessing:** grayscale conversion, Gaussian blur, Otsu thresholding [2] and deskewing improve results
  for classical OCR.
- **Handwriting:** classical OCR is not reliable on handwriting. Multimodal vision-language models can read much of it,
  but they run in the cloud.

### 2.5 Comparative Gap Analysis

| Feature | Manual explanation | Health portals | Generic chatbot | MedSimplify AI |
|---|---|---|---|---|
| Reads the user's own report | Yes | No | Only if pasted | Yes |
| Stays within the report's reference range | Yes | No | Not guaranteed | Yes (checked) |
| Avoids diagnosis | Varies | Varies | Not guaranteed | Enforced by guardrails |
| Hindi and Marathi | Varies | Rare | Yes | Yes |
| Tracks history and trends | No | No | No | Yes |
| Answers questions about the report | Yes | No | Yes | Yes, grounded |
| Privacy controls (PII scrub, delete file) | n/a | n/a | No | Yes |

---

## Chapter 3: Proposed System

### 3.1 Overview of MedSimplify AI
MedSimplify AI is a web application with a Streamlit front end and a FastAPI back end. The pipeline is:

```
Report (PDF/image) -> validation -> text extraction / OCR -> parsing (test, value, unit, range)
 -> range analysis -> short summary + AI explanation (with guardrails) -> multilingual output
 -> dashboard -> history, trends, overview -> report-grounded Q&A and history chatbot
```

### 3.2 Core Architectural Principles
1. **Deterministic first.** Numbers are extracted and compared by code, not by the AI.
2. **AI only for language.** The LLM turns structured rows into friendly text; it never supplies values or ranges.
3. **Verify before trust.** Anything read by OCR or handwriting recognition is unverified until the user confirms it.
4. **Fail safe.** If the AI fails or breaks a rule, a template answer in the same language is shown.
5. **Privacy by default.** Personal data is scrubbed, uploads are deleted after reading, the key stays on the server.

### 3.3 Key Features and Value Proposition
- Upload by drag and drop (PDF, JPG, JPEG, PNG, WebP, up to 10 MB).
- Colour-coded results table, editable so the user can correct misread values.
- **Short summary of each report** (deterministic, non-diagnostic).
- AI explanation in English, Hindi or Marathi.
- Report-grounded Q&A and a **history chatbot** that uses all of a client's confirmed reports.
- **Client history** stored in a database, with a **history overview** that compares each test's latest value with the
  previous one.
- Interactive trend charts with the reference band.
- Optional handwritten-note reading with consent.
- Export of the summary as text.

---

## Chapter 4: System Design and Architecture

### 4.1 Block Diagram and High-Level Architecture
See Fig. 1 in `docs/DIAGRAMS.md`. There are four layers:

| Layer | Technology | Role |
|---|---|---|
| UI | Streamlit (Python) | Upload, results table, explanation, chat, trends, language switch |
| API | FastAPI with Pydantic | REST endpoints, validation, orchestration |
| Processing and analysis | PyMuPDF, OpenCV, RapidOCR (Tesseract fallback), regex parser, range analyzer | Text extraction, parsing, status tagging |
| AI layer | Google Gemini via `google-genai` | Explanation, Q&A, chatbot, handwriting vision; guarded by validators |
| Persistence | SQLite via SQLAlchemy 2.0 | Users, reports, test results, chat messages |

### 4.2 Use Case and Data Flow Diagrams
See Fig. 2 (DFD level 0), Fig. 3 (DFD level 1) and Fig. 7 (use cases). The actor is the Patient (user). Use cases:
Upload report, Confirm or correct values, View summary, Change language, Ask questions, Chat about history,
View history overview, View trends, Export summary.

### 4.3 Entity-Relationship and Relational Schema Design
See Fig. 4. Tables:

- **users**(user_id, full_name, email unique, created_at)
- **reports**(report_id, user_id FK, report_date, date_confirmed, file_name, upload_date, source, verified,
  stored_path, explanations JSON)
- **test_results**(result_id, report_id FK, test_name, observed_value, unit, ref_min, ref_max, status)
- **chat_messages**(message_id, user_id FK, role, content, created_at) for the history chatbot

Notes on the columns added beyond the basic schema:
- `source` is `printed` or `handwritten`.
- `verified` is false while the values come from OCR or handwriting and have not been confirmed by the user.
- `date_confirmed` records whether the report date was found in the document or entered by the user.
- `stored_path` exists only while the uploaded file waits to be parsed; it is cleared when the file is deleted.
- `explanations` caches the AI explanation per language so the same report does not call the model twice.
- Foreign keys use `ON DELETE CASCADE`. A small idempotent migration adds new columns to older databases.

### 4.4 Sequence Diagrams
See Fig. 5 (upload and analyze), Fig. 6 (Q&A and chatbot) and Fig. 8 (handwriting and verification flow).

### 4.5 REST API

| Endpoint | Method | Purpose |
|---|---|---|
| `/users` | POST | Get or create a user by e-mail (no password; a lightweight identity for a college project) |
| `/upload-report` | POST | Upload file (`user_id`, optional `report_date`, `handwritten`, `consent`); returns `report_id` |
| `/analyze-report` | POST | Extract, parse, tag, summarise and explain; returns results, `short_summary`, `summary_explanation`, notice |
| `/report/{id}` | GET | Report metadata and results |
| `/report/{id}/results` | PUT | Save corrected values; this counts as the user's verification |
| `/report/{id}/ask` | POST | Question about a single report |
| `/reports/history` | GET | List of a user's reports |
| `/reports/tests` | GET | Distinct tests with confirmed results |
| `/reports/comparison` | GET | Time series for one test |
| `/users/{user_id}/overview?language=` | GET | History overview: per-test latest vs previous value, direction, report count, short summary |
| `/users/{user_id}/chat` | POST | Ask the history chatbot (`question`, `language`) |
| `/users/{user_id}/chat` | GET | Read stored chat messages |
| `/users/{user_id}/chat` | DELETE | Clear the stored chat |
| `/health` | GET | Liveness check |

---

## Chapter 5: Methodology and Implementation Details

### 5.1 Document Ingestion and Image Preprocessing (OpenCV)
**Validation** (`backend/utils/files.py`): the extension must be pdf, jpg, jpeg, png or webp; the declared MIME type
must be one of the allowed types (or generic); the first bytes of the file must match the format (magic bytes), so a
renamed `.exe` is rejected; the size is limited to 10 MB (HTTP 413). Files are stored under a random UUID name and
the original file name is only kept as text.

**Preprocessing** (`backend/utils/image_proc.py`): small images are upscaled; the image is converted to grayscale,
blurred with a Gaussian filter, and binarised with Otsu's method. If more than 35% of the pixels become black (shadows
on a phone photo), the system switches to CLAHE contrast equalisation with an adaptive threshold. Skew is estimated
with a projection-profile search over angles in the range of plus or minus 10 degrees and corrected by rotation. This
binarised image is used by the Tesseract fallback.

### 5.2 Text Extraction and OCR Engine
- **Text PDFs:** PyMuPDF reads word boxes, and lines are rebuilt by grouping words with similar vertical positions so
  that each table row becomes one text line. This text is exact, so the result is marked verified.
- **Scanned pages and images:** a PDF page with fewer than 30 characters is treated as a scan and rendered at 250 DPI.
  The image is read by **RapidOCR**, a pip-installable engine with bundled ONNX models that needs no separate
  installation. Detected text boxes are grouped into reading-order lines. If RapidOCR cannot be loaded or fails,
  **Tesseract** (`--psm 6` on the preprocessed image) is tried; if neither is available the API returns a clear
  HTTP 503 message.
- **Why OCR output is "unverified":** OCR can drop a decimal point (for example 7.2 read as 72). Therefore every
  OCR-read report is marked `verified = false` and the user must confirm or correct the values in an editable table
  before the AI explanation, Q&A or trends are available.

### 5.3 Medical Information Parsing via Pattern Matchers
`backend/services/parser_service.py` extracts four fields per line. Because the reference range is at the end of a
lab line, the parser finds the range first and then parses the left part:
1. Range patterns: `a - b` (hyphen, en dash, em dash or "to"), `< x` / "up to" / "less than", `> x` / "greater
   than". Optional brackets and a trailing unit are accepted.
2. The remaining head is split into test name, value, an optional high/low flag (H or L) and unit.
3. Numbers with thousands separators (for example 150,000) are handled.
4. Lines that are not tests (page numbers, age, phone, patient name, headers) are rejected. A range whose minimum is
   greater than its maximum is rejected.
5. Exact duplicates (repeated headers on multi-page reports) are dropped.
6. The report date is detected from lines such as "Collected on" using a day-first interpretation, as is usual in
   India. If no date is found the upload date is used and the user can correct it.

The example from the guide, `HbA1c 7.2 % 4.0 - 5.6`, gives test = HbA1c, value = 7.2, unit = %, min = 4.0, max = 5.6.

### 5.4 Reference Range Evaluation Algorithm
`backend/services/range_service.py`:

```python
def analyze_range(observed, ref_min, ref_max):
    if ref_min is None and ref_max is None: return "Unable to Determine"
    if ref_min is not None and observed < ref_min: return "Below Reference Range"
    if ref_max is not None and observed > ref_max: return "Above Reference Range"
    return "Within Reference Range"
```

One-sided ranges such as `< 100` are supported. A missing range is never guessed.

### 5.5 Short Summary of a Report
For every analysed report the API returns `short_summary`, a short deterministic text built without the AI. It states
how many tests were read, how many are within, above or below the printed reference range and how many could not be
compared, and lists the names of the tests that are outside the range. It uses only the neutral wording
"outside the reference range provided in the report" and never names a condition. Because it is built from the tagged
rows with templates, it is available even without an API key, and it is localised in English, Hindi and Marathi.

### 5.6 LLM Prompt Engineering and Context Grounding
`backend/services/llm_service.py`:
- **Context:** the model receives a JSON list of `{test, value, unit, reference_range, status}` built from the
  database, with the test names scrubbed of personal data. The text is wrapped in `<report>` and `<question>` tags and
  the system prompt says that text inside these tags is data, not instructions (a defence against prompt injection).
- **System prompt:** never diagnose or name a condition; refer only to the report's reference range; do not change
  numbers, units or ranges; if the information is absent, say "This information is not provided in your report.";
  always remind the user to consult a qualified healthcare professional.
- **Model availability:** the configured model is tried first. Temporary errors (HTTP 429, 500, 502, 503, 504) are
  retried with exponential backoff, and if the model stays busy or has been retired (404) the next model in a
  fallback chain is tried. Real errors such as a bad request are not hidden.
- **Guardrails on the output** (`backend/utils/guardrails.py`): the output is rejected if it contains a disease or
  condition name (English, Hindi and Marathi list), diagnostic phrasing such as "you have...", or any number that is
  not in the report context (a whitelist of allowed numbers; Hindi and Marathi digits are normalised first). One
  retry is made. If it fails again, the deterministic template explanation is used and shown with a note.
- **Disclaimer:** a localised reminder to consult a healthcare professional is appended to every explanation.
- **Caching:** only accepted AI explanations are cached per report and language; fallback text is never cached.

### 5.7 Multilingual Translation Pipeline
Numbers, units and ranges stay as ASCII digits taken from the report, and the model is told to write the text in the
target language (English, Hindi or Marathi) without changing them. The guardrail confirms this by comparing every
number in the output with the report. The user interface labels, the disclaimer, status names and the template
fallbacks exist in all three languages (the same set of keys for each language is checked). Switching the language
re-runs the analysis, because the explanation is cached per language.

### 5.8 Handwritten Notes (Vision Path)
Ordinary OCR is not reliable on handwriting, so a separate, optional path is provided (`vision_service.py`):
1. The user chooses "Handwritten note / photo" and must tick a consent box. The server also enforces this
   (HTTP 400 without consent), because the whole image, including any names or phone numbers on it, is sent to
   Google Gemini and cannot be scrubbed locally.
2. The image is downscaled to at most 2000 px and re-encoded as JPEG, which also removes EXIF data such as GPS.
   PDFs are rendered up to 5 pages.
3. Gemini is asked, with a structured JSON schema, to return only values that are written down, with units and
   reference ranges only if written. It must skip illegible items and must not guess digits or supply typical
   ranges.
4. The answer is sanity-checked (implausible numbers dropped, duplicates removed, date must be valid and not in the
   future).
5. The result is **unverified**. No AI explanation, Q&A or trend entry is produced until the user confirms or corrects
   the values. The raw file is deleted after reading.

### 5.9 Historical Storage, Trends and Overview
- **Storage:** every report, its confirmed test rows and its date are stored per user. Only verified reports take part
  in trends, the overview and the chatbot.
- **Trends:** values are grouped by (user, test name, case-insensitive) and ordered by report date. The UI plots them
  with Plotly and shades the reference band of the latest report.
- **History overview** (`GET /users/{user_id}/overview`): for each test that the client has, the latest value is
  compared with the previous value and the direction is returned as up, down or same, together with the number of
  reports that contain the test and a short summary. The comparison is arithmetic only; it does not say that a change
  is good or bad.

### 5.10 History Chatbot
`POST /users/{user_id}/chat` lets the client ask questions such as "How did my HbA1c change?" The context given to
the model contains the client's verified reports (dates, tests, values, units, ranges, statuses). Messages are stored in
the `chat_messages` table, so the conversation can be shown again (`GET /users/{user_id}/chat`) and cleared
(`DELETE /users/{user_id}/chat`). The same safeguards as in 5.6 apply: personal data is scrubbed from the question,
the output is validated against the context (numbers from the question may be echoed), and if the model is
unavailable or the answer breaks a rule, a deterministic answer is used. If the history does not contain the answer
the bot replies that the information is not provided in the reports.

### 5.11 Privacy and Security Measures
| Measure | Implementation |
|---|---|
| API key isolation | Stored in the backend `.env` file, excluded from version control, never sent to the browser |
| PII minimisation | E-mail, phone or ID numbers and labelled names are replaced with placeholders before text goes to the LLM; the AI sees only structured test rows |
| Data retention | The uploaded file is deleted right after parsing; only extracted rows are kept |
| Input validation | Extension, MIME type, magic bytes and size checks; Pydantic schemas for JSON bodies; SQL through the ORM |
| Handwriting consent | Required in the UI and enforced by the API |
| Prompt-injection defence | Report and question text are marked as data in the prompt |
| Disclaimer | Shown on every screen |

---

## Chapter 6: Results and Discussion

### 6.1 User Interface
The Streamlit interface has a language switch (English, Hindi, Marathi), a profile step (name and e-mail), and three
areas: **Report** (upload, colour-coded table, short summary, explanation, export, editable values), **Ask**
(chat for the current report and the history chatbot) and **Trends** (test selector, line chart with reference band,
table, and history overview). A sidebar lists the client's earlier reports. _(Insert screenshots here as Figures 6.1 to
6.6: login, upload, results, explanation in Hindi, chat, trend chart.)_

### 6.2 Parsing Accuracy Analysis on Sample Reports
The accuracy of the parser and the OCR path is measured with the script and sample set described in
`docs/ACCURACY.md`, which also lists what the samples were and what they cannot show. This report quotes no figure from
it, so that the numbers are always taken from the latest run. An honest reading of those results needs one caution:
the available samples are synthetic or limited, so they show that the method works on typical layouts but are not a
clinical-grade measurement across all laboratories.

### 6.3 Sample AI Simplifications across Languages
For the guide's example (HbA1c 7.2 % with range 4.0-5.6) the system produces an explanation that states the value,
the printed range and that the value is above the reference range, in English, Hindi or Marathi, with the numbers
unchanged, and ends with the reminder to consult a healthcare professional. _(Insert real screenshots or output text
from your own run.)_ During development a live handwritten-note test returned values such as TSH 3.1 and a Hindi
explanation after confirmation, which demonstrated the consent, verification and multilingual path end to end.

### 6.4 Historical Trend Line Charts
When a user has several confirmed reports for the same test, the Trends tab draws a line with markers for each date and
shades the reference range. The automated test `test_history_and_trend` checks the data behind the chart for three
reports (values 6.1, 6.8 and 7.2 in date order). _(Insert a chart screenshot.)_

### 6.5 Evaluation of Report-Grounded Q&A Response Integrity
- A question about a test in the report returns the report's value.
- A question about a test not in the report returns "This information is not provided in your report."
- Model output with a disease name or an invented number is rejected and replaced by the template answer.
These behaviours are covered by automated tests (see Chapter 7).

### 6.6 Discussion
The main design lesson is that the safest place for numbers is deterministic code. The language model is used only to
phrase the result, and its output is checked. A second lesson is that OCR errors are silent: a dropped decimal point
looks like a valid number. For that reason the system asks the user to confirm every OCR-read value instead of trying to
hide the error with more preprocessing.

---

## Chapter 7: System Testing and Validation

### 7.1 Test Plan and Test Suites
The project has an automated suite of 63+ tests written with pytest (parser, range analyzer, guardrails, image
preprocessing, API flow, handwriting flow, retry and model-fallback logic). Code style is checked with ruff. The
mapping of the twelve test cases from the project guide to real tests is in `docs/TEST_REPORT.md`, including which
cases are automated and which must be checked manually.

### 7.2 Unit, Integration and Security Test Results
- **Unit tests:** parser line variants, range tagging, PII scrubbing, guardrail rules, skew correction.
- **Integration tests:** the API is exercised through FastAPI's test client with generated PDFs, without a Gemini key,
  so the template path is tested; the AI path is tested by replacing the model call with fixed outputs.
- **Security tests:** executable file and fake PDF rejected, oversize rejected, unknown user rejected, handwriting
  without consent rejected, API key not required by the client.
The exact pass count of the latest run is recorded in `docs/TEST_REPORT.md`.

### 7.3 LLM Hallucination Risk Assessment
| Risk | Control |
|---|---|
| Invented number | Number whitelist against the report context |
| Disease name or "you have..." | Term list in three languages plus phrase patterns, with one retry |
| Invented reference range | Ranges come only from the report; handwriting prompt forbids supplying them |
| Instruction hidden in report text | Text marked as data; PII scrubbing; output validation |
| Model outage | Retry, model fallback chain, template fallback |
| Wrong digit from OCR | Confirm-before-explain step |
Residual risk: a harmful statement that uses none of the listed terms cannot be excluded by a word list alone, which
is why the prompt, the structured context and the disclaimer are used together.

---

## Chapter 8: Limitations and Future Scope

### 8.1 Technical Limitations
1. **OCR sensitivity:** blurred, tilted or low-resolution scans can produce wrong text. Every OCR result must be
   confirmed by the user.
2. **Handwriting needs a cloud model.** The image leaves the machine, so consent is required, an internet
   connection is needed and the quality depends on the writing. Handwritten notes rarely contain reference ranges, so
   most values show "Unable to Determine".
3. **Unconventional layouts:** multi-nested or multi-column tables may be parsed wrongly or skipped.
4. **Qualitative results** such as "Negative" or "Trace" cannot be compared numerically.
5. **Limited testing data:** the parser and OCR path have been evaluated mainly on synthetic and a few sample
   documents, not on a large collection of real laboratory reports.
6. **API dependency:** AI explanations and the chatbot need internet access and an API key; otherwise template
   answers are shown, which are accurate but less friendly.
7. **Lightweight identity:** users are identified by e-mail without a password, which is suitable for a prototype but
   not for real patient data. SQLite is used for development.
8. **Word-list guardrail:** the disease list is finite.

### 8.2 Recommended Future Enhancements
1. Retrieval-augmented generation with a vetted medical knowledge base.
2. More languages (Tamil, Telugu, Gujarati, Bengali).
3. Voice input and text-to-speech.
4. A local open model (for example through Ollama) so handwriting and chat need no cloud call.
5. Native mobile app.
6. Real authentication, encryption of stored data and PostgreSQL for production.
7. Evaluation on a larger set of real, consented laboratory reports.

---

## Chapter 9: Conclusion and References

### 9.1 Summary of Contributions
- A complete pipeline from PDF or image to structured, range-tagged, plain-language results in three languages.
- A strictly non-diagnostic design enforced by prompts, validators and a deterministic fallback.
- A confirm-before-explain safeguard for the errors that OCR and handwriting reading can introduce.
- Persistent client history, per-report short summaries, a history overview, trend charts and a history-wide chatbot.
- A privacy-aware design (PII scrubbing, file deletion, consent for cloud handwriting reading, server-side key).
- An automated test suite and a documented test plan.

### 9.2 References (IEEE format)

[1] R. Smith, "An overview of the Tesseract OCR engine," in *Proc. 9th Int. Conf. Document Analysis and Recognition
(ICDAR)*, Curitiba, Brazil, 2007, pp. 629-633.

[2] N. Otsu, "A threshold selection method from gray-level histograms," *IEEE Trans. Syst., Man, Cybern.*, vol. 9, no. 1,
pp. 62-66, Jan. 1979.

[3] G. Bradski, "The OpenCV Library," *Dr. Dobb's Journal of Software Tools*, 2000.

[4] J. Ji *et al.*, "Survey of hallucination in natural language generation," *ACM Computing Surveys*, vol. 55, no. 12,
pp. 1-38, 2023.

[5] P. Lewis *et al.*, "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural
Information Processing Systems (NeurIPS)*, vol. 33, 2020, pp. 9459-9474.

[6] FastAPI documentation. [Online]. Available: https://fastapi.tiangolo.com

[7] Streamlit documentation. [Online]. Available: https://docs.streamlit.io

[8] PyMuPDF documentation. [Online]. Available: https://pymupdf.readthedocs.io

[9] Google, "Gemini API documentation." [Online]. Available: https://ai.google.dev/gemini-api/docs

[10] RapidOCR project. [Online]. Available: https://github.com/RapidAI/RapidOCR

_Check each reference against its source and your college's format before submission._
