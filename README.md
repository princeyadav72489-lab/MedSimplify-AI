# MedSimplify AI

AI-based medical report interpretation and simplification system. Upload a lab report (PDF/image),
get every value compared against **the report's own reference range**, a plain-language explanation in
English / Hindi / Marathi, report-grounded Q&A, and trend charts across reports.

**Non-diagnostic by design.** The app never names diseases or diagnoses; LLM output is validated
(no disease terms, no invented numbers) and replaced by a template summary if it fails.

## Pipeline

```
PDF/Image -> PyMuPDF text (or RapidOCR for scans) -> regex parser (test, value, unit, range)
 -> range analyzer -> Gemini explanation + guardrails -> SQLite -> Streamlit dashboard / Plotly trends
```

## Handwritten notes (optional path)

Choose **Handwritten note / photo** when uploading. Local OCR cannot read handwriting, so this path sends
the image to **Google Gemini vision** (needs `GEMINI_API_KEY`). Safeguards:

- Explicit consent is required (enforced by the API, not just the UI). The whole image leaves your
  machine, including any names or phone numbers on it, which cannot be scrubbed locally.
- Results are **unverified**: no AI explanation, Q&A or trend entry until you confirm or correct the values.
- Only values actually written are extracted. The model never supplies reference ranges, so handwritten
  values usually show "Can't compare".
- The raw image is deleted after reading. Formats: PDF, JPG, PNG, WebP.

## History, short summary and chatbot

- Every confirmed report is stored per client (SQLite). The **History** tab shows a short, deterministic summary
  (how many tests are within/above/below the report's own ranges, and what changed since the previous reading).
- Each report also shows an **At a glance** summary above the table. No AI is used for these summaries.
- The **Chatbot** tab answers questions about *all* of a client's confirmed reports (for example "How did my HbA1c
  change?"); chat turns are stored and can be cleared. Answers are checked by the same guardrails and fall back to a
  template answer if the model is unavailable. A "This report only" mode is also available.

## Docs

`docs/` has the project report, diagrams (Mermaid), panel Q&A, test report and a parsing-accuracy write-up
(`uv run python -m scripts.accuracy`; synthetic data only). `requirements.txt` is exported from `uv.lock`.

## Setup (Windows / PowerShell)

```powershell
uv sync
Copy-Item .env.example .env        # then set GEMINI_API_KEY
```

Scanned PDFs/images are read with RapidOCR (pure pip, models bundled, runs offline; nothing else to
install). Tesseract is used only as an optional fallback if RapidOCR fails.

Without `GEMINI_API_KEY` the app still works using deterministic template explanations.

## Run

```powershell
uv run uvicorn backend.main:app --reload     # API  -> http://127.0.0.1:8000/docs
uv run streamlit run frontend/app.py         # UI   -> http://localhost:8501
```

## Develop

```powershell
uv run pytest
uv run ruff check . ; uv run ruff format .
```

## Layout

| Path | Purpose |
| :-- | :-- |
| `backend/routes/` | `/upload-report`, `/analyze-report`, `/report/{id}`, `/report/{id}/ask`, `/reports/history`, `/reports/comparison` (+ `/users`, `/reports/tests`, `PUT /report/{id}/results`) |
| `backend/services/` | PDF text, OCR, parser, range analyzer, LLM |
| `backend/utils/` | image preprocessing, upload validation, guardrails, i18n strings |
| `frontend/` | Streamlit app, components, UI translations |
| `tests/` | parser, range, guardrails, deskew, full API flow |

## Privacy notes

- Raw uploads are deleted right after parsing; only parsed values are stored.
- Only structured values (PII-scrubbed) go to the LLM, never the document text.
- The API key lives only in the backend `.env`.
- Identity is e-mail only, with no authentication. Fine for a college demo, not for real patient data.

> MedSimplify AI is a college project for educational report interpretation only. It does not provide
> medical advice or clinical diagnosis.
