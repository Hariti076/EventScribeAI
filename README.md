# EventScribe AI

**Evidence-grounded institutional report generation using Retrieval-Augmented Generation (RAG)**

Upload event documents. Verify the facts. Export a structured, editable report.

> Every event ends with a formal report, and writing it by hand is slow. A normal AI chatbot makes up dates and numbers. EventScribe AI solves this with RAG: the organizer uploads the event's own documents, the system finds the relevant passages, and each report section is written only from that evidence. A human verifies the facts first, and the report is exported as PDF, DOCX, or HTML.

## Links

| | |
| --- | --- |
| Live app | https://eventscribeai.vercel.app |
| Repository | https://github.com/Hariti076/EventScribeAI |
| API | https://eventscribe-ai-backend.onrender.com |
| Health check | https://eventscribe-ai-backend.onrender.com/api/health |
| API docs | https://eventscribe-ai-backend.onrender.com/docs |
| Test report | [TEST_REPORT.md](TEST_REPORT.md) |
| Monitoring | [MONITORING_REPORT.md](MONITORING_REPORT.md) |
| Academic notes | [docs/ACADEMIC.md](docs/ACADEMIC.md) |

<p>
  <a href="https://eventscribeai.vercel.app">
    <img src="docs/screenshots/qr.png" width="148" alt="QR code for the live app">
  </a>
  <br>
  <sub>Scan to open the live app.</sub>
</p>

## Screenshots

| Landing page | Sign in |
| --- | --- |
| ![Landing page](docs/screenshots/landing.png) | ![Sign in](docs/screenshots/sign-in.png) |
| **Workspace dashboard** | **Report editor** |
| ![Workspace dashboard](docs/screenshots/dashboard.png) | ![Report editor](docs/screenshots/editor.png) |

## Contents

1. [The problem](#1-the-problem)
2. [The idea](#2-the-idea)
3. [How it works](#3-how-it-works)
4. [Core concepts](#4-core-concepts)
5. [Why this design](#5-why-this-design)
6. [Features](#6-features)
7. [Architecture](#7-architecture)
8. [Technology stack](#8-technology-stack)
9. [Quick start](#9-quick-start)
10. [Configuration](#10-configuration)
11. [Deployment](#11-deployment)
12. [Quality and testing](#12-quality-and-testing)
13. [Project structure](#13-project-structure)
14. [Known limitations](#14-known-limitations)
15. [Glossary](#15-glossary)
16. [Team](#16-team)

---

## 1. The problem

Every workshop, seminar, internship, and institutional event ends with the same chore: a formal report.

The raw material already exists, as circulars, schedules, attendance sheets, feedback forms, and photos. Turning it into a polished document is slow and error-prone:

- Facts are scattered across many files and formats.
- Reports are rewritten from scratch for every event.
- Each department or college demands its own template.
- A generic chatbot writes fluent text, then invents dates, names, and numbers that were never in the source material.

An official institutional record cannot afford invented facts.

### Why a plain chatbot fails here

A large language model (LLM) is trained to predict the next word. It does not look facts up. When it is asked about an event it has never seen, it still produces an answer that sounds right. This failure is called **hallucination**. For a report that will be signed, filed, or audited, a fluent but unverified sentence is worse than a missing one.

## 2. The idea

> Do not ask an AI to remember the event. Show it the evidence, and make a human confirm the facts.

EventScribe AI treats report writing as an **evidence pipeline**, not a text-generation task.

| Principle | What it means |
| --- | --- |
| Grounded | Every section is written from passages retrieved from the organizer's own documents. |
| Verified | Extracted facts pass through a Verification Center before they shape the report. |
| Template-driven | The report structure comes from a template. The model fills sections. |
| Editable | The draft is a starting point. Organizers edit content and formatting before export. |
| Honest | Mock mode is stamped, and known limitations are documented. |

## 3. How it works

```mermaid
flowchart LR
    A[Create event] --> B[Upload documents]
    B --> C[Extract and index]
    C --> D[Verify facts]
    D --> E[Choose template]
    E --> F[Generate sections]
    F --> G[Edit and format]
    G --> H[Export]
```

1. **Create an event.** Describe the workshop, seminar, internship, or institutional event.
2. **Upload documents.** Add circulars, schedules, and attendance or feedback files. Samples are in [`sample_documents/`](sample_documents/).
3. **Extract and index.** Text is split into chunks, embedded, and stored in a per-event FAISS index.
4. **Verify.** The Verification Center shows extracted facts. The organizer confirms or corrects them.
5. **Review analytics.** Attendance and feedback are summarized as charts.
6. **Choose a template.** Use one of 15 standard templates, upload a college template, or build a custom one.
7. **Generate.** Each template section retrieves its own evidence, and the active model writes that section only.
8. **Edit and format.** Revise the text in the content editor and style the document in Format Studio.
9. **Export.** Download PDF, DOCX, HTML, or a documentation ZIP.

## 4. Core concepts

This section explains the theory behind each step, so the project can be understood without reading the code.

### 4.1 Retrieval-Augmented Generation (RAG)

A language model knows only what it saw during training. It knows nothing about a specific event. RAG adds two steps around the model:

1. **Retrieve** the passages most relevant to the section being written.
2. **Generate** that section from those passages, using them as context.

The model's job changes from *recalling* an event it never saw to *summarizing* evidence placed in front of it. That change is what makes the output suitable for a formal record.

```mermaid
flowchart LR
    Q[Section to write] --> R[Retrieve evidence<br/>from event documents]
    R --> P[Prompt = instructions<br/>+ evidence]
    P --> L[Language model]
    L --> S[Grounded section text]
```

### 4.2 From documents to searchable evidence

Before anything can be retrieved, documents must be turned into a form that can be searched by meaning.

| Step | What happens | Why it matters |
| --- | --- | --- |
| **Extraction** | Text is pulled out of the uploaded files. | The system works on text, not on file formats. |
| **Chunking** | The text is split into small passages. | A whole document is too long to hand to a model. Small passages can be matched precisely. |
| **Embedding** | Each chunk is converted to a vector, a list of numbers that represents its meaning. This project uses `sentence-transformers/all-MiniLM-L6-v2`. | Chunks with similar meaning get similar vectors, even when the wording differs. |
| **Indexing** | The vectors are stored in a FAISS index. | FAISS finds the closest vectors quickly. |
| **Search** | The section's query is embedded the same way, and the nearest chunks are returned. | The model receives only the most relevant evidence. |

An example of why meaning-based search helps: a section about "participant satisfaction" can still find a feedback passage that says "attendees rated the sessions highly", even though the two share almost no words.

### 4.3 Per-event vector index

Each event has its own FAISS index. One event's documents stay out of another event's report, and one user's data stays out of another user's.

### 4.4 Section-by-section generation

The report is written one template section at a time. Each section gets its own retrieval, so the model sees only evidence that matters for that section.

- The context stays small and focused.
- A weak section can be regenerated without touching the others.
- Each section can be traced back to the passages used to write it.

### 4.5 Structure and content are separate

College reference templates supply **structure only**. They are not added to an event index, so sample text inside a template cannot enter the event's facts.

- The **template** decides the section list and order.
- The **documents** decide the facts.
- The **model** only connects the two in readable prose.

### 4.6 Human-in-the-loop verification

Automatic extraction is fast but imperfect: a date may be misread, or a name may be split across lines. The Verification Center sits between extraction and generation, so an organizer can correct a fact before it is written into the report. Fixing one fact at this stage is cheaper than finding it wrong in a finished report.

### 4.7 Analytics from structured data

Attendance and feedback files are numeric and tabular. They are summarized as counts, averages, and charts instead of being left to a language model to describe. Numbers come from calculation, and the model only writes the surrounding narrative.

### 4.8 Pluggable model providers

The writer is a swappable component behind one interface, so the pipeline does not depend on one vendor.

| Provider | Role |
| --- | --- |
| GroqCloud `openai/gpt-oss-120b` | Production writer |
| Mock mode | Stamped draft with no API key, for demos and offline tests |
| Ollama | Local alternative |

Mock mode exists so the whole pipeline can be demonstrated and tested without cost or network access. Its output is clearly stamped, so a mock draft cannot be mistaken for a real one.

### 4.9 Rendering and export

The report is held as structured content and rendered through HTML and CSS. The same content can then be exported to different formats.

| Format | Use |
| --- | --- |
| PDF | Final submission and printing |
| DOCX | Further editing in Word |
| HTML | Web viewing |
| ZIP | Full documentation bundle |

Format Studio changes layout and style (fonts, margins, borders, alignment) without changing the content, so formatting and writing stay separate concerns.

## 5. Why this design

| Decision | Reason | Trade-off |
| --- | --- | --- |
| **RAG instead of fine-tuning** | Each event has new facts. RAG reads them at request time, with no retraining. | Quality depends on retrieval quality. |
| **FAISS, local and open source** | Free, fast, and runs without a separate service. | Indexes are files that must be stored durably. |
| **Local embeddings** | No per-call cost, and documents are not sent to a third party for embedding. | Needs a one-time model download and some CPU time. |
| **Section-wise prompts** | Focused context and easier regeneration. | More model calls than a single prompt. |
| **Human verification step** | Catches extraction errors before they spread. | Adds one manual step. |
| **SQLite** | No setup, simple, and enough for this scale. | Needs a persistent disk in the cloud, and does not scale like a server database. |
| **Separate frontend and API** | Each part deploys and scales on its own. | Two services to configure, joined by `VITE_API_URL` and CORS. |
| **Mock mode** | Demos and tests need no key and no cost. | Mock text is not real model output. |
| **API keys on the backend only** | The browser never sees a secret. | The backend must be running for any generation. |

## 6. Features

### Workflow

- Accounts, sessions, and per-user events, documents, and reports
- Document upload and text extraction
- FAISS retrieval over each event's own documents
- Verification Center for fact confirmation

### Insight

- Attendance and feedback analytics with charts

### Authoring

- 15 standard templates, college-template upload, and custom templates
- Content editor with section-level control
- Format Studio for layout and style
- Final preview before export

### Output

- PDF, DOCX, HTML, and documentation ZIP export
- Report archive

## 7. Architecture

```mermaid
flowchart LR
    U[Organizer] --> FE[React and Vite]
    FE -->|REST /api| BE[FastAPI]
    BE --> DB[(SQLite)]
    BE --> EX[Extraction]
    EX --> EMB[MiniLM embeddings]
    EMB --> IDX[(FAISS index per event)]
    IDX --> RAG[Retrieval]
    RAG --> LLM{Provider}
    LLM --> G[GroqCloud]
    LLM --> M[Mock]
    LLM --> O[Ollama]
    BE --> EXP[PDF, DOCX, HTML, ZIP]
```

The browser talks only to FastAPI. FastAPI stores users, events, chunks, and reports in SQLite, keeps one FAISS index per event, and asks the active provider to write each section from retrieved evidence. API keys stay on the backend.

The live frontend is on Vercel. The live API is on Render.

### Layers

| Layer | Responsibility |
| --- | --- |
| Interface | Forms, verification screens, editor, Format Studio, preview |
| API | Authentication, events, uploads, generation, export |
| Data | SQLite records plus one FAISS index per event |
| Intelligence | Embeddings, retrieval, and the model provider |
| Output | HTML rendering and PDF, DOCX, HTML, ZIP export |

## 8. Technology stack

| Layer | Choice |
| --- | --- |
| Interface | React 18, Vite, React Router |
| API | Python 3.12, FastAPI |
| Database | SQLite |
| Retrieval | FAISS and `sentence-transformers/all-MiniLM-L6-v2` |
| Production model | GroqCloud `openai/gpt-oss-120b` |
| Documents | HTML and CSS, Playwright or Edge for PDF, ReportLab fallback, python-docx |
| Hosting | Vercel for the frontend, Render for the API |

## 9. Quick start

Python 3.12 and Node.js 20 are the versions used for the release build.

Clone the repository:

```bash
git clone https://github.com/Hariti076/EventScribeAI.git
cd EventScribeAI
```

Copy the example environment file when you want to override the defaults:

```powershell
Copy-Item .env.example .env
```

Mock mode needs no API key.

Start the API:

```bash
cd backend
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload --port 8000
```

Start the interface in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). The Vite server proxies `/api` to `http://127.0.0.1:8000`, so `VITE_API_URL` can stay empty during local development.

Demo accounts are created only when `EVENTSCRIBE_ENV=development`.

| Role | Email | Password |
| --- | --- | --- |
| Organizer | `organizer@eventscribe.local` | `demo1234` |
| Admin | `admin@eventscribe.local` | `admin1234` |

## 10. Configuration

| Variable | Purpose |
| --- | --- |
| `LLM_PROVIDER` | `groq`, `ollama`, or mock |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_API_KEY` | GroqCloud key, in `.env`, the host secret store, or Settings |
| `EVENTSCRIBE_ENV` | `development` enables demo accounts. `production` disables them. |
| `JWT_SECRET` | Signing secret of at least 32 characters for any shared deployment |
| `CORS_ORIGINS` | Exact frontend origins, separated by commas |
| `DATA_DIR` | Directory for SQLite, uploads, reports, charts, and FAISS indexes |
| `SQLITE_PATH` | Path to the SQLite file |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` |
| `VITE_API_URL` | Public API origin for a production frontend build, with no trailing slash |

## 11. Deployment

The frontend and the API are separate services. A Vercel deploy alone cannot generate reports.

### Vercel

| Setting | Value |
| --- | --- |
| Root directory | Repository root |
| Framework | Vite |
| Install command | `npm install --prefix frontend` |
| Build command | `npm run build --prefix frontend` |
| Output directory | `frontend/dist` |
| `VITE_API_URL` | Public API origin, with no trailing slash |

`vercel.json` sets those commands and rewrites direct URLs such as `/dashboard` to `index.html`.

### Render

`render.yaml` describes the Docker web service.

| Setting | Value |
| --- | --- |
| Runtime | Docker |
| Dockerfile path | `backend/Dockerfile` |
| Docker context | `backend` |
| Health check | `/api/health` |
| Disk mount | `/var/data` |
| Plan | A persistent disk is not available on the free plan |

Set `LLM_PROVIDER`, `GROQ_MODEL`, `GROQ_API_KEY`, `EVENTSCRIBE_ENV=production`, `JWT_SECRET`, `CORS_ORIGINS`, `DATA_DIR=/var/data`, `SQLITE_PATH=/var/data/eventscribe.db`, and `EMBEDDING_MODEL` from [Configuration](#10-configuration). Do not commit secret values.

`GET /api/health` returns `{"status":"ok","service":"eventscribe-ai-backend"}`. Interactive docs are at `/docs`.

SQLite, uploads, reports, charts, and FAISS indexes are files under `DATA_DIR`. An ephemeral disk loses them when the instance stops.

## 12. Quality and testing

From `backend`:

```bash
py -m pytest tests/test_api.py -q --tb=line
```

From `frontend`:

```bash
npm test
npm run build
```

Release audit on 8 December 2026, measured on the Vite production preview:

| Check | Result |
| --- | --- |
| Automated tests | 17 passed, 0 failed, 1 skipped, 2 blocked |
| Lighthouse performance | 96 |
| Lighthouse accessibility | 98 |
| Lighthouse best practices | 100 |
| Lighthouse SEO | 100 |

The skipped test is the mobile Playwright journey. Locust and the Docker image build were not run in that audit. Details are in [TEST_REPORT.md](TEST_REPORT.md) and [MONITORING_REPORT.md](MONITORING_REPORT.md).

## 13. Project structure

```text
EventScribeAI/
├── backend/             FastAPI app, retrieval, providers, export
├── frontend/            React and Vite interface
├── docs/                Academic notes and screenshots
├── notebooks/           LoRA experiment, not used by the API
├── sample_documents/    Example uploads
├── testing/             Load-test assets
├── monitoring/          Prometheus and Grafana files
├── .github/workflows/   CI
├── docker-compose.yml
├── render.yaml
├── vercel.json
├── PROGRESS.md
├── TEST_REPORT.md
└── MONITORING_REPORT.md
```

## 14. Known limitations

- Scanned PDFs without a text layer are not read. There is no OCR step.
- Mock sections still open with the recorded title, date, and venue. The measured Groq sample repeated a demonstration across short sections.
- The LoRA notebook has not been trained, and its adapter is not connected to the API.
- React Router 6 has advisories fixed in 7.x. This app does not use server-side rendering. Sign-in accepts only a same-origin path. The package was not upgraded.
- A host with an ephemeral disk is not durable storage for this SQLite application.
- Locust and the Docker image build were not executed in the release audit.

## 15. Glossary

| Term | Meaning |
| --- | --- |
| **LLM** | Large language model. A model that generates text by predicting the next word. |
| **Hallucination** | Fluent text that states facts not supported by any source. |
| **RAG** | Retrieval-Augmented Generation. Retrieve evidence first, then generate from it. |
| **Chunk** | A small passage cut from a document, the unit that is searched. |
| **Embedding** | A vector of numbers that represents the meaning of a piece of text. |
| **Vector index** | A structure that finds the vectors closest to a query vector. |
| **FAISS** | An open-source library for fast similarity search over vectors. |
| **Grounding** | Tying generated text to retrieved source evidence. |
| **Human-in-the-loop** | A person reviews or corrects the output between automated steps. |
| **Mock mode** | Offline draft generation with no API call, clearly stamped. |
| **Provider** | The model backend that writes text: GroqCloud, Ollama, or mock. |
| **SPA rewrite** | A rule that serves `index.html` for direct URLs in a single-page app. |

## 16. Team

Prasad V. Potluri Siddhartha Institute of Technology, Vijayawada.

| Name |
| --- |
| Parakala Lakshmi Hariti |
| Nelakuditi Varshini |
| Pulapa HimaSri |
| Penugonda VijayaBaby Santhoshini Vaishnavi |

---

*Built so that every sentence in a report can be traced back to evidence.*
