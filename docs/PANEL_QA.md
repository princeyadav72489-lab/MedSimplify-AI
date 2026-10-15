# MedSimplify AI: Panel Presentation and Viva Guide

## 1. Two-minute pitch (say this first)

"Patients get lab reports full of abbreviations, numbers and reference ranges, and most cannot tell whether a value is
normal. Searching online or asking a general chatbot can give scary or even invented answers.

MedSimplify AI takes the report as a PDF or image, reads every test with its value, unit and printed reference range,
and tells the user in plain English, Hindi or Marathi whether each value is within, above or below the range in
*their own report*. It never diagnoses and never names a disease.

Three things make it safe. First, the numbers and comparisons are done by normal code, not by AI. Second, the AI only
phrases the result, and its output is checked: no disease names, no 'you have...', and no number that is not in the
report. If a check fails, a template answer is shown. Third, if a scanned number might be misread, the user must confirm
it before any explanation is produced.

The system also keeps each client's history, gives a short summary of every report, compares the latest value of each
test with the previous one, draws trend charts, and has a chatbot that answers questions from the client's whole
history. Handwritten doctor notes can be read too, but only with the user's explicit consent because that image goes to
Google Gemini."

**Suggested demo order (5 minutes):** upload a text PDF -> show table and short summary -> switch to Hindi ->
ask "What is my HbA1c?" -> ask about something not in the report (shows the refusal) -> upload a second report ->
show trend and overview -> show the history chatbot -> (optional) handwritten note with the consent box and confirm step.

---

## 2. Core presentation questions (updated for the system as built)

### Q1. What is the core concept of your project?
**Answer:** MedSimplify AI converts complex lab reports into simple, multilingual explanations. It extracts test
values, compares them with the report's own reference ranges, explains the result in English, Hindi or Marathi, stores the
history, and lets the user ask questions, all without ever diagnosing a disease.
**Technical:** An end-to-end pipeline: PyMuPDF for text PDFs, RapidOCR (with Tesseract as fallback) for scans, a regex
parser, a bound comparator, and a guardrailed Gemini LLM for explanation, Q&A and chat. FastAPI and SQLite on the back end,
Streamlit on the front end.

### Q2. What exact problem does it solve?
**Answer:** Patients cannot understand medical terms or reference ranges, reports are in technical English, old reports
are separate files, and generic AI tools may hallucinate. This tool gives personal explanations grounded in the user's
report.
**Technical:** It handles layout variety (parsing), the accessibility gap (language and wording) and hallucination risk
(grounded context, validators, deterministic fallback), and adds longitudinal comparison.

### Q3. Where exactly is AI used?
**Answer:** In three places: OCR (to read scanned images), the LLM (to explain results in plain language and answer
questions), and the vision model (only for handwritten notes). The numbers and the in-range/out-of-range decision are
not AI; they are plain code.
**Technical:** RapidOCR uses neural text detection and recognition models (ONNX). Gemini does contextual simplification,
report-grounded Q&A and zero-shot translation. Gemini vision transcribes handwriting into a JSON schema.

### Q4. Why use an external LLM API instead of training your own model?
**Answer:** Training a medical language model needs huge data and computing power. An API gives strong language and
translation ability, so our effort goes into correct extraction, guardrails and integration.
**Technical:** Pre-trained models give strong zero-shot multilingual output. Safety comes from context-bounded prompts
and output validation, not from training. We also added a model fallback chain so a busy or retired model does not stop
the app.

### Q5. How do you prevent hallucinations?
**Answer:** The AI gets only structured data from the report, a system prompt that forbids diagnosis, and then its answer
is checked by code. If it fails the check, we show a template answer instead.
**Technical:** Retrieval-grounded prompting (the context is the report's JSON rows), negative constraints, report text
marked as data (prompt-injection defence), output validation (disease term list in three languages, "you have" patterns, number
whitelist against the context) with one retry, and a deterministic fallback.

### Q6. Why is the system strictly non-diagnostic?
**Answer:** Diagnosis needs a doctor, history and clinical tests. Our tool only helps people understand what their
numbers mean relative to the report's reference range.
**Technical:** Diagnosis has safety, legal and ethical consequences. Scoping to reference-range comparison, using the
phrase "outside the reference range provided in the report", and blocking disease names in output keeps the system within
safe limits.

---

## 3. Viva questions and answers

1. **What is the difference between OCR and NLP in your system?**
   OCR converts the pixels of a scan into text. NLP/LLM work starts after that: structure the text, simplify the
   terms and answer questions.

2. **Why can't we send the PDF directly to an LLM?**
   Tables, layouts and scans make LLM reading of numbers less reliable, and a model can silently change a digit.
   Extracting values with code first keeps numbers exact, and the LLM only sees clean structured rows. (The one exception
   is handwriting, where we use a vision model, and then the user must confirm every value.)

3. **What happens if OCR extracts an incorrect number?**
   OCR can drop a decimal point (for example 7.2 becomes 72). So every OCR-read or handwriting-read report is marked
   *unverified*. The table is shown in an editable grid, and **no explanation, Q&A, chatbot use or trend entry is
   allowed until the user confirms or corrects the values**. We also apply Otsu thresholding, an adaptive fallback for
   shadows and deskewing for the Tesseract fallback path. Text PDFs are exact and need no confirmation.

4. **How does the system handle missing reference ranges?**
   The status becomes "Unable to Determine". The system never invents or guesses a range. One-sided ranges such as
   `< 100` are handled.

5. **How do you protect patient data privacy?**
   Personal data (e-mails, phone and ID numbers, labelled names) is scrubbed before any text goes to the LLM, and the AI
   receives only test rows. Uploaded files are deleted right after parsing. The API key lives only in the backend `.env`.
   Handwriting reading is the exception (the image goes to Gemini), so it needs explicit consent that the server enforces.

6. **What database are you using and why?**
   SQLite for the prototype because it needs no setup. SQLAlchemy lets us move to PostgreSQL later by changing the
   connection string.

7. **How are historical reports compared?**
   Results are stored with the report date. For a test such as HbA1c we query all verified rows for that user and test name
   (case-insensitive) ordered by date and plot them with Plotly. The overview compares the latest value with the previous
   one and shows up, down or same, without saying good or bad.

8. **What makes this an AI and Data Science project?**
   Computer vision (preprocessing and OCR), NLP (parsing, prompting, multilingual generation), generative AI
   (explanation, Q&A, chatbot, handwriting vision) and data analytics (relational schema and time-series visualisation).

---

## 4. Extra likely questions

9. **The handwriting path sends images to Google. Is that a privacy problem?**
   Yes, it is a real trade-off, so it is optional and opt-in. The image can contain a name or phone number that we cannot
   scrub locally. The user must tick a consent box, and the API refuses the upload without it (HTTP 400), so it cannot be
   bypassed by calling the API directly. The image is downsized and re-encoded (which removes EXIF such as GPS) and
   deleted after reading. The prompt tells the model not to output personal data. A fully local alternative would be an open
   vision model, which is in our future scope.

10. **Why do you have a chain of Gemini models?**
    Models can be busy (HTTP 503), rate limited (429) or retired (404). We retry temporary errors with exponential
    backoff and then move to the next model in the chain. We do not hide real errors such as a bad request. This keeps
    the app working when one model is overloaded. If everything fails, the template answer is used, so the user always gets a
    correct, though plainer, explanation.

11. **How exactly does the number whitelist work?**
    After the model answers, we pull every number out of the text (Hindi and Marathi digits are converted first) and
    check that each one appears in the report context, with small allowance for list numbering. A number that is not in the
    report (for example the model saying "9.9") makes the answer invalid. The same applies in Q&A, where numbers typed by the
    user in the question may be repeated.

12. **A word list cannot catch every diagnosis. Is that safe enough?**
    No single control is enough, so we use layers: the system prompt, a context made only of the report's rows, the
    validator (disease terms in English, Hindi and Marathi plus "you have..." patterns), the constant disclaimer, and the
    template fallback. We state openly that the list is finite, and that is listed under limitations.

13. **What does the short summary show and why is it not generated by the AI?**
    It lists how many tests are within, above or below the printed range and names those outside it. It is built from the
    tagged rows with templates, so it is always correct, instant, free, works offline and cannot hallucinate. The LLM is used
    only for the longer friendly explanation.

14. **How does the history chatbot differ from the per-report Q&A?**
    Per-report Q&A sees one report. The history chatbot sees all of the client's *verified* reports, so it can answer "how
    did my HbA1c change?". Messages are stored in the `chat_messages` table, so the conversation survives a reload and
    can be cleared. It uses the same scrubbing, validation and "not provided" refusal, and a deterministic answer if the
    model is down.

15. **Why RapidOCR instead of Tesseract as the main OCR?**
    Tesseract needs a separate program installed on the computer, and a missing install broke the app. RapidOCR installs
    with `pip`, includes its models and runs offline. Tesseract is still used as an automatic fallback if RapidOCR
    cannot run. In both cases the user confirms the values.

16. **How accurate is the parser?**
    Be honest: it was tested on typical line formats, generated PDFs and a few images, and the measured results are in
    `docs/ACCURACY.md`. We have not tested on a large set of real reports from many laboratories, and unusual layouts
    can be missed. That is why the editable table exists and why a line the parser cannot read is skipped, never guessed.

17. **How do you stop a malicious file or request?**
    The file must have an allowed extension, an allowed MIME type and matching magic bytes (so a renamed `.exe` fails),
    and a size under 10 MB. Files get random names. Request bodies are validated by Pydantic. SQL goes through the ORM, so
    there is no string-built SQL. Text from the report is marked as data in the prompt so instructions hidden inside a report
    are not followed.

18. **What are the main limitations?**
    OCR errors on poor scans (handled by confirmation); handwriting needs a cloud model and rarely has ranges; qualitative
    results such as "Negative" cannot be compared numerically; layouts with nested tables may fail; identity is by e-mail
    with no password (prototype only); AI features need internet. Future work: local models, RAG, more languages, voice,
    real authentication and PostgreSQL.
