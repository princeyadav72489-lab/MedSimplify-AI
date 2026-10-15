# MedSimplify AI: Diagrams

All diagrams are written in [Mermaid](https://mermaid.js.org). They render on GitHub and in VS Code (Markdown
Preview Mermaid Support extension). To get images for the report, paste a block into https://mermaid.live and export PNG/SVG.

---

## Fig. 1: Overall System Architecture

```mermaid
flowchart TD
    subgraph UI ["Frontend (Streamlit)"]
        A["Upload, language switch,<br/>results table, chat, trends"]
    end

    subgraph API ["Backend API (FastAPI)"]
        B["Routes: upload, analysis,<br/>qa, history, overview, chat"]
    end

    subgraph PROC ["Document processing"]
        C{"File type?"}
        D["PyMuPDF text extractor"]
        E["OpenCV preprocess"]
        F["RapidOCR (primary)"]
        G["Tesseract (fallback)"]
        V["Gemini vision<br/>(handwritten, consent only)"]
        T["Raw text lines"]
    end

    subgraph EXT ["Extraction and analysis"]
        H["Regex parser:<br/>test, value, unit, range"]
        I["Range analyzer:<br/>Within / Above / Below / Unable"]
        S["Short summary builder<br/>(deterministic)"]
    end

    subgraph AI ["AI layer"]
        L["Context builder<br/>+ PII scrubber"]
        M["Gemini LLM<br/>(model fallback chain)"]
        N["Guardrails:<br/>no disease names, number whitelist"]
        O["Template fallback"]
    end

    subgraph DATA ["Persistence"]
        P[("SQLite:<br/>users, reports,<br/>test_results, chat_messages")]
        Q["Plotly trend charts"]
    end

    A <-->|"REST / JSON"| B
    B --> C
    C -->|"Text PDF"| D
    C -->|"Scan or image"| E
    E --> F
    F -.->|"if unavailable"| G
    C -->|"Handwritten"| V
    D --> T
    F --> T
    G --> T
    T --> H
    V --> I
    H --> I
    I --> S
    I --> P
    I --> L
    L --> M
    M --> N
    N -->|"passes"| B
    N -->|"fails twice or LLM down"| O
    O --> B
    S --> B
    P --> Q
    Q --> A
```

---

## Fig. 2: DFD Level 0 (Context Diagram)

```mermaid
flowchart LR
    U(["Patient / User"])
    SYS["MedSimplify AI System"]
    LLM(["Google Gemini API"])

    U -->|"Report file, language,<br/>corrections, questions"| SYS
    SYS -->|"Results table, short summary,<br/>explanation, answers, trends, overview"| U
    SYS -->|"Scrubbed structured test data<br/>(handwriting path: image, with consent)"| LLM
    LLM -->|"Text explanation / answer<br/>/ transcribed values"| SYS
```

---

## Fig. 3: DFD Level 1

```mermaid
flowchart TD
    U(["Patient / User"])

    P1["1.0 Upload and validate"]
    P2["2.0 Extract text<br/>(PyMuPDF / OCR / vision)"]
    P3["3.0 Parse test, value,<br/>unit, range"]
    P4["4.0 Analyze range<br/>and build short summary"]
    P5["5.0 Verify and correct<br/>values"]
    P6["6.0 AI explain / Q&A / chat<br/>with guardrails"]
    P7["7.0 History, trends,<br/>overview"]

    D1[("D1 Temporary uploads")]
    D2[("D2 Users, reports,<br/>test_results")]
    D3[("D3 Chat messages")]
    LLM(["Gemini API"])

    U -->|"file, consent flag"| P1
    P1 -->|"validated file"| D1
    D1 --> P2
    P2 -->|"text or transcribed rows"| P3
    P3 -->|"structured rows"| P4
    P4 -->|"tagged rows, summary"| D2
    D2 -->|"unverified rows"| P5
    U -->|"confirm / edit"| P5
    P5 -->|"verified rows"| D2
    D2 -->|"verified rows"| P6
    U -->|"language, question"| P6
    P6 <-->|"scrubbed context"| LLM
    P6 -->|"messages"| D3
    P6 -->|"explanation, answers"| U
    D2 --> P7
    D3 --> P7
    P7 -->|"charts, overview, history"| U
    P2 -.->|"delete raw file"| D1
```

---

## Fig. 4: Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ REPORTS : "has"
    USERS ||--o{ CHAT_MESSAGES : "writes"
    REPORTS ||--o{ TEST_RESULTS : "contains"

    USERS {
        int user_id PK
        string full_name
        string email "unique"
        datetime created_at
    }

    REPORTS {
        int report_id PK
        int user_id FK
        date report_date
        bool date_confirmed "date found or confirmed"
        string file_name
        datetime upload_date
        string source "printed or handwritten"
        bool verified "false until user confirms OCR or handwriting values"
        string stored_path "only while awaiting parse"
        json explanations "cache per language"
    }

    TEST_RESULTS {
        int result_id PK
        int report_id FK
        string test_name
        float observed_value
        string unit
        float ref_min
        float ref_max
        string status
    }

    CHAT_MESSAGES {
        int message_id PK
        int user_id FK
        string role "user or assistant"
        string content
        datetime created_at
    }
```

---

## Fig. 5: Sequence Diagram, Upload and Analyze

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant API as FastAPI
    participant DOC as PyMuPDF / OCR
    participant PAR as Parser + Range analyzer
    participant LLM as Gemini + Guardrails
    participant DB as SQLite

    User->>UI: Choose file and language
    UI->>API: POST /upload-report
    API->>API: Validate extension, MIME, magic bytes, size
    API->>DB: Create report (verified = true for printed)
    API-->>UI: report_id
    UI->>API: POST /analyze-report
    API->>DOC: Extract text (OCR only for scans)
    DOC-->>API: Text lines and used_ocr flag
    API->>PAR: Parse lines, tag status
    PAR-->>API: Rows with status
    API->>API: Delete raw file
    API->>DB: Save rows (verified = not used_ocr)
    alt rows need verification (OCR used)
        API-->>UI: notice = needs_verification, no explanation
        User->>UI: Confirm or correct values
        UI->>API: PUT /report/{id}/results
        API->>DB: Replace rows, verified = true
        UI->>API: POST /analyze-report
    end
    API->>API: Build short summary
    API->>LLM: Scrubbed structured context
    LLM-->>API: Explanation text
    alt guardrails pass
        API->>DB: Cache explanation per language
    else fails twice or LLM down
        API->>API: Use template explanation (not cached)
    end
    API-->>UI: Results, short_summary, explanation, disclaimer
    UI-->>User: Table, summary, explanation
```

---

## Fig. 6: Sequence Diagram, Q&A and History Chatbot

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant API as FastAPI
    participant DB as SQLite
    participant LLM as Gemini + Guardrails

    User->>UI: Type a question
    alt question about the open report
        UI->>API: POST /report/{id}/ask
        API->>DB: Load report rows
        Note over API: If report is unverified, ask user to confirm first
    else question about history
        UI->>API: POST /users/{user_id}/chat
        API->>DB: Load verified reports and rows
        API->>DB: Save user message in chat_messages
    end
    API->>API: Scrub personal data from question
    API->>LLM: Report data and question (marked as data)
    LLM-->>API: Answer
    alt output valid (no disease names, numbers in context)
        API-->>UI: Answer + disclaimer
    else invalid or LLM unavailable
        API-->>UI: Deterministic answer from stored rows,<br/>or "not provided in your report"
    end
    API->>DB: Save assistant message (chat only)
    UI-->>User: Show answer
    User->>UI: Reopen chat later
    UI->>API: GET /users/{user_id}/chat
    API-->>UI: Stored messages
```

---

## Fig. 7: Use Case Diagram

```mermaid
flowchart LR
    P(["Patient / User"])

    subgraph SYS ["MedSimplify AI"]
        UC1("Create profile")
        UC2("Upload report")
        UC3("Confirm or correct values")
        UC4("View results and short summary")
        UC5("Change language")
        UC6("Ask questions about a report")
        UC7("Chat about full history")
        UC8("View history overview")
        UC9("View trend charts")
        UC10("Export summary")
        UC11("Upload handwritten note")
        UC12("Give consent for cloud reading")
    end

    G(["Gemini API"])

    P --- UC1
    P --- UC2
    P --- UC3
    P --- UC4
    P --- UC5
    P --- UC6
    P --- UC7
    P --- UC8
    P --- UC9
    P --- UC10
    P --- UC11
    UC11 -.->|"includes"| UC12
    UC11 -.->|"includes"| UC3
    UC6 --- G
    UC7 --- G
    UC4 --- G
    UC11 --- G
```

---

## Fig. 8: Handwriting and Verification Flow

```mermaid
flowchart TD
    A["User selects<br/>'Handwritten note / photo'"] --> B{"Consent box ticked?"}
    B -->|"No"| C["Upload blocked:<br/>API returns HTTP 400"]
    B -->|"Yes"| D["Validate file and store<br/>(verified = false)"]
    D --> E["Downscale to max 2000 px,<br/>re-encode as JPEG (EXIF removed)"]
    E --> F["Send image to Gemini vision<br/>with JSON schema"]
    F --> G{"API key set and<br/>call succeeded?"}
    G -->|"No"| H["Clear error (HTTP 503)"]
    G -->|"Yes"| I["Sanity filter: drop implausible numbers,<br/>duplicates, bad dates"]
    I --> J["Delete raw image"]
    J --> K["Show table as UNVERIFIED<br/>(no explanation, no Q&A, no trends)"]
    K --> L["User confirms or edits values<br/>PUT /report/{id}/results"]
    L --> M["verified = true"]
    M --> N["Short summary, AI explanation, Q&A,<br/>history, trends unlocked"]
```

The same confirm-before-explain step is used for printed scans that went through OCR, because OCR can drop a
decimal point. A text PDF read by PyMuPDF is exact and is verified automatically.
