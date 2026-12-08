<div align="center">

# EventScribe AI

**Evidence-grounded institutional report generation using Retrieval-Augmented Generation (RAG)**

Upload event documents. Verify the facts. Export a structured, editable report.

[![Live app](https://img.shields.io/badge/Live%20App-Vercel-black?logo=vercel)](https://eventscribeai.vercel.app)
[![API](https://img.shields.io/badge/API-Render-46E3B7?logo=render&logoColor=white)](https://eventscribe-ai-backend.onrender.com/docs)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![RAG](https://img.shields.io/badge/RAG-FAISS-blueviolet)

</div>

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

<p align="center">
  <a href="https://eventscribeai.vercel.app">
    <img src="docs/screenshots/qr.png" width="148" alt="QR code for the live app">
  </a>
  <br>
  <sub>Scan to open the live app. The app, repository, health check, and API docs returned HTTP 200 on 8 December 2026.</sub>
</p>

## Screenshots

| Landing page | Sign in |
| --- | --- |
| ![Landing page](docs/screenshots/landing.png) | ![Sign in](docs/screenshots/sign-in.png) |
| Workspace dashboard | Report editor |
| ![Workspace dashboard](docs/screenshots/dashboard.png) | ![Report editor](docs/screenshots/editor.png) |

## Contents

1. [The problem](#1-the-problem)
2. [The idea](#2-the-idea)
3. [How it works](#3-how-it-works)
4. [Core concepts](#4-core-concepts)
5. [Features](#5-features)
6. [Architecture](#6-architecture)
7. [Technology stack](#7-technology-stack)
8. [Quick start](#8-quick-start)
9. [Configuration](#9-configuration)
10. [Deployment](#10-deployment)
11. [Quality and testing](#11-quality-and-testing)
12. [Project structure](#12-project-structure)
13. [Known limitations](#13-known-limitations)
14. [Team](#14-team)

## 1. The problem

Every workshop, seminar, internship, and institutional event ends with the same chore: a formal report.

The raw material already exists, as circulars, schedules, attendance sheets, feedback forms, and photos. Turning it into a polished document is slow and error-prone:

- Facts are scattered across many files and formats.
- Reports are rewritten from scratch for every event.
- Each department or college demands its own template.
- A generic chatbot writes fluent text, then invents dates, names, and numbers that were never in the source material.

An official institutional record cannot afford invented facts.

## 2. The idea

> Do not ask an AI to remember the event. Show it the evidence, and make a human confirm the facts.

EventScribe AI treats report writing as an evidence pipeline.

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

### Retrieval-Augmented Generation

A language model knows nothing about a specific event. RAG adds two steps:

1. **Retrieve** the passages most relevant to the section being written.
2. **Generate** that section from those passages.

The model summarizes evidence instead of recalling an event it never saw.

### Per-event vector index

Each event has its own FAISS index, built with `sentence-transformers/all-MiniLM-L6-v2`. One event's documents stay out of another event's report.

### Section-by-section generation

The report is written one template section at a time. Each section gets its own retrieval, so the context stays on that section.

### Structure and content

College reference templates supply structure only. They are not added to an event index, so sample text from a template cannot enter the event's facts.

### Human verification

Extraction is fast and imperfect. The Verification Center sits between extraction and generation, so the organizer can correct a fact before it is written into the report.

### Model providers

| Provider | Role |
| --- | --- |
| GroqCloud `openai/gpt-oss-120b` | Production writer |
| Mock mode | Stamped draft with no API key, for demos and offline tests |
| Ollama | Local alternative |

## 5. Features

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

## 6. Architecture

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

## 7. Technology stack

| Layer | Choice |
| --- | --- |
| Interface | React 18, Vite, React Router |
| API | Python 3.12, FastAPI |
| Database | SQLite |
| Retrieval | FAISS and `sentence-transformers/all-MiniLM-L6-v2` |
| Production model | GroqCloud `openai/gpt-oss-120b` |
| Documents | HTML and CSS, Playwright or Edge for PDF, ReportLab fallback, python-docx |
| Hosting | Vercel for the frontend, Render for the API |

## 8. Quick start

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

## 9. Configuration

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

## 10. Deployment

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

Set `LLM_PROVIDER`, `GROQ_MODEL`, `GROQ_API_KEY`, `EVENTSCRIBE_ENV=production`, `JWT_SECRET`, `CORS_ORIGINS`, `DATA_DIR=/var/data`, `SQLITE_PATH=/var/data/eventscribe.db`, and `EMBEDDING_MODEL` from [Configuration](#9-configuration). Do not commit secret values.

`GET /api/health` returns `{"status":"ok","service":"eventscribe-ai-backend"}`. Interactive docs are at `/docs`.

SQLite, uploads, reports, charts, and FAISS indexes are files under `DATA_DIR`. An ephemeral disk loses them when the instance stops.

## 11. Quality and testing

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

## 12. Project structure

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

## 13. Known limitations

- Scanned PDFs without a text layer are not read. There is no OCR step.
- Mock sections still open with the recorded title, date, and venue. The measured Groq sample repeated a demonstration across short sections.
- The LoRA notebook has not been trained, and its adapter is not connected to the API.
- React Router 6 has advisories fixed in 7.x. This app does not use server-side rendering. Sign-in accepts only a same-origin path. The package was not upgraded.
- A host with an ephemeral disk is not durable storage for this SQLite application.
- Locust and the Docker image build were not executed in the release audit.

## 14. Team

Prasad V. Potluri Siddhartha Institute of Technology, Vijayawada.

| Name |
| --- |
| Parakala Lakshmi Hariti |
| Nelakuditi Varshini |
| Pulapa HimaSri |
| Penugonda VijayaBaby |
| Santhoshini Vaishnavi |

---

<div align="center">

Built so that every sentence in a report can be traced back to evidence.

</div>
