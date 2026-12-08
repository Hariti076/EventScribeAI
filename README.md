<div align="center">

# EventScribe AI

**Evidence-grounded institutional report generation using Retrieval-Augmented Generation (RAG)**

Upload your event documents. Verify the facts. Get a structured, editable, export-ready report.

[![Frontend](https://img.shields.io/badge/Live%20App-Vercel-black?logo=vercel)](https://eventscribeai.vercel.app)
[![Backend](https://img.shields.io/badge/API-Render-46E3B7?logo=render&logoColor=white)](https://eventscribe-ai-backend.onrender.com/docs)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![RAG](https://img.shields.io/badge/RAG-FAISS-blueviolet)

[Live Demo](https://eventscribeai.vercel.app) · [Repository](https://github.com/Hariti076/EventScribeAI) · [API](https://eventscribe-ai-backend.onrender.com) · [Health](https://eventscribe-ai-backend.onrender.com/api/health) · [API Docs](https://eventscribe-ai-backend.onrender.com/docs) · [Test Report](TEST_REPORT.md) · [Monitoring](MONITORING_REPORT.md) · [Academic Notes](docs/ACADEMIC.md)

The QR code opens the live app. On 8 December 2026 the app, the repository, the health check, and the API docs each returned HTTP 200.

![QR code for the live app](docs/screenshots/qr.png)

</div>

---

## Screenshots

![Landing page](docs/screenshots/landing.png)

![Sign in](docs/screenshots/sign-in.png)

![Workspace dashboard](docs/screenshots/dashboard.png)

![Report editor](docs/screenshots/editor.png)

---

## Table of Contents

1. [The Problem](#1-the-problem)
2. [The Idea](#2-the-idea)
3. [How It Works](#3-how-it-works)
4. [Core Concepts](#4-core-concepts)
5. [Features](#5-features)
6. [Architecture](#6-architecture)
7. [Technology Stack](#7-technology-stack)
8. [Quick Start](#8-quick-start)
9. [Configuration](#9-configuration)
10. [Deployment](#10-deployment)
11. [Quality and Testing](#11-quality-and-testing)
12. [Project Structure](#12-project-structure)
13. [Known Limitations](#13-known-limitations)
14. [Team](#14-team)

---

## 1. The Problem

Every workshop, seminar, internship, and institutional event ends with the same chore: **a formal report**.

The raw material already exists, as circulars, schedules, attendance sheets, feedback forms, and photos. But turning it into a polished document is slow and error-prone:

- Facts are scattered across many files and formats.
- Reports are rewritten from scratch for every event.
- Each department or college demands its own template.
- Handing the job to a generic AI chatbot is risky. It writes fluent text but **invents dates, names, and numbers** that were never in the source material.

An official institutional record cannot afford invented facts.

## 2. The Idea

> **Do not ask an AI to remember the event. Show it the evidence, and make a human confirm the facts.**

EventScribe AI treats report writing as an **evidence pipeline**, not a text-generation task:

| Principle | What it means in the product |
| --- | --- |
| **Grounded** | Every section is written from passages retrieved from the organizer's own documents. |
| **Verified** | Extracted facts pass through a human Verification Center before they shape the report. |
| **Template-driven** | The structure of the report comes from a template, so the model fills sections instead of improvising a document. |
| **Editable** | The draft is a starting point. Organizers edit content and formatting before export. |
| **Honest** | Mock mode is clearly stamped, and known limitations are documented. |

## 3. How It Works

```
 Create event  →  Upload documents  →  Extract & index  →  Verify facts
                                                                │
 Export  ←  Preview & Format  ←  Edit draft  ←  Generate sections (RAG)  ←  Pick template
```

1. **Create an event.** Describe the workshop, seminar, internship, or institutional event.
2. **Upload documents.** Add circulars, schedules, attendance and feedback files. Sample files are in [`sample_documents/`](sample_documents/).
3. **Extract and index.** Text is extracted, split into chunks, embedded, and stored in a per-event FAISS index.
4. **Verify.** The Verification Center shows the facts extracted from the documents. The organizer confirms or corrects them.
5. **Review analytics.** Attendance and feedback are summarized as charts.
6. **Choose a template.** Pick one of 15 standard templates, upload a college template, or build a custom one.
7. **Generate.** For each template section, the system retrieves the most relevant evidence and asks the active model to write that section only.
8. **Edit and format.** Refine the text in the content editor and style the document in Format Studio.
9. **Export.** Download PDF, DOCX, HTML, or a full documentation ZIP.

## 4. Core Concepts

### Retrieval-Augmented Generation (RAG)

A language model on its own only knows what it was trained on. It knows nothing about *your* event. RAG fixes this in two steps:

1. **Retrieve.** Find the passages in the uploaded documents that are most relevant to the section being written.
2. **Generate.** Give the model those passages as context and ask it to write from them.

The model's job shifts from *recalling* to *summarizing evidence*, which is what makes the output suitable for a formal record.

### Per-event vector index

Each event owns its own FAISS index, built from embeddings produced by `sentence-transformers/all-MiniLM-L6-v2`. Because the index is isolated per event, one event's documents can never leak into another event's report.

### Section-by-section generation

Instead of one giant prompt, the report is written **one template section at a time**. Each section gets its own targeted retrieval, which keeps the context focused and the output on topic.

### Structure vs. content

College reference templates supply **structure only**. They are never added to an event's index, so a template's sample text cannot contaminate the facts of your event.

### Human-in-the-loop verification

Automated extraction is fast but imperfect. The Verification Center puts the organizer between extraction and generation, so errors are caught before they are written into the report.

### Pluggable model providers

The writer is a swappable provider behind one interface:

| Provider | Purpose |
| --- | --- |
| **GroqCloud** `openai/gpt-oss-120b` | Production writer |
| **Mock mode** | Runs with no API key. Produces a stamped draft so the full pipeline can be demoed and tested offline. |
| **Ollama** | Local alternative for private or offline use |

## 5. Features

**Workflow**
- Accounts, sessions, and per-user events, documents, and reports
- Document upload and text extraction
- FAISS retrieval over each event's own documents
- Verification Center for fact confirmation

**Insight**
- Attendance and feedback analytics with charts

**Authoring**
- 15 standard templates, college-template upload, and custom templates
- Content editor with section-level control
- Format Studio for layout and style
- Final preview before export

**Output**
- PDF, DOCX, HTML, and documentation ZIP export
- Report archive for past reports

## 6. Architecture

```mermaid
flowchart LR
    U[Organizer] --> FE[React + Vite<br/>Vercel]
    FE -->|REST /api| BE[FastAPI<br/>Render]

    subgraph Backend
        BE --> DB[(SQLite<br/>users, events,<br/>chunks, reports)]
        BE --> EX[Extraction<br/>& Chunking]
        EX --> EMB[MiniLM<br/>Embeddings]
        EMB --> IDX[(FAISS index<br/>one per event)]
        BE --> RAG[Retrieval]
        IDX --> RAG
        RAG --> LLM{Active Provider}
        LLM --> G[GroqCloud<br/>gpt-oss-120b]
        LLM --> M[Mock mode]
        LLM --> O[Ollama]
        BE --> EXP[Export Engine<br/>PDF / DOCX / HTML / ZIP]
    end
```

The browser talks only to FastAPI. FastAPI stores users, events, chunks, and reports in SQLite, keeps one FAISS index per event, and asks the active provider to write each template section from retrieved evidence. **API keys stay on the backend** and are never exposed to the browser.

## 7. Technology Stack

| Layer | Choice |
| --- | --- |
| Interface | React 18, Vite, React Router |
| API | Python 3.12, FastAPI |
| Database | SQLite |
| Retrieval | FAISS and `sentence-transformers/all-MiniLM-L6-v2` |
| Production model | GroqCloud `openai/gpt-oss-120b` |
| Document output | HTML/CSS, Playwright or Edge PDF, ReportLab fallback, python-docx |
| Hosting | Vercel (frontend), Render (backend) |

## 8. Quick Start

**Requirements:** Python 3.12 and Node.js 20.

**1. Clone**

```bash
git clone https://github.com/Hariti076/EventScribeAI.git
cd EventScribeAI
```

**2. Optional environment file**

```powershell
Copy-Item .env.example .env
```

Mock mode needs no API key, so you can skip configuration and try the whole pipeline immediately.

**3. Start the backend**

```bash
cd backend
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload --port 8000
```

**4. Start the frontend** (second terminal)

```bash
cd frontend
npm install
npm run dev
```

**5. Open** [http://localhost:5173](http://localhost:5173)

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so `VITE_API_URL` can stay empty during local development.

**Demo accounts** (created only when `EVENTSCRIBE_ENV=development`):

| Role | Email | Password |
| --- | --- | --- |
| Organizer | `organizer@eventscribe.local` | `demo1234` |
| Admin | `admin@eventscribe.local` | `admin1234` |

## 9. Configuration

| Variable | Purpose |
| --- | --- |
| `LLM_PROVIDER` | `groq`, `ollama`, or mock mode |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_API_KEY` | GroqCloud key. Set in `.env`, in the host secret store, or in Settings. |
| `EVENTSCRIBE_ENV` | `development` enables demo accounts and a sample event. `production` disables both. |
| `JWT_SECRET` | Session signing secret. Set a unique value of at least 32 characters before any shared deployment. |
| `CORS_ORIGINS` | Exact frontend origin(s), comma separated |
| `DATA_DIR` | Directory for SQLite, uploads, reports, charts, and FAISS indexes |
| `SQLITE_PATH` | SQLite database file path |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` |
| `VITE_API_URL` | Public backend origin for production frontend builds, no trailing slash |

## 10. Deployment

> The frontend and backend deploy separately. Deploying the frontend alone will not make report generation work.

### Frontend on Vercel

| Setting | Value |
| --- | --- |
| Root directory | Repository root |
| Framework | Vite |
| Install command | `npm install --prefix frontend` |
| Build command | `npm run build --prefix frontend` |
| Output directory | `frontend/dist` |
| Environment variable | `VITE_API_URL` = public backend origin |

`vercel.json` already contains these settings and the SPA rewrite that routes direct URLs such as `/dashboard` to `index.html`.

### Backend on Render

`render.yaml` describes a Docker web service. Create a Blueprint from this repository, or create a Web Service manually:

| Setting | Value |
| --- | --- |
| Runtime | Docker |
| Dockerfile path | `backend/Dockerfile` |
| Docker context | `backend` |
| Health check path | `/api/health` |
| Disk mount | `/var/data` |
| Plan | Starter or higher (persistent disks are not available on the free plan) |

Set `LLM_PROVIDER`, `GROQ_MODEL`, `GROQ_API_KEY`, `EVENTSCRIBE_ENV=production`, `JWT_SECRET`, `CORS_ORIGINS`, `DATA_DIR=/var/data`, `SQLITE_PATH=/var/data/eventscribe.db`, and `EMBEDDING_MODEL` as described in [Configuration](#9-configuration). Never commit secret values.

**Health check:** `GET /api/health` returns `{"status":"ok","service":"eventscribe-ai-backend"}`. Interactive API docs are served at `/docs`.

**Persistence note:** SQLite, uploaded documents, generated reports, charts, and FAISS indexes are plain files under `DATA_DIR`. On a host with an ephemeral disk they are lost when the instance restarts, so keep `DATA_DIR` on a mounted persistent disk.

## 11. Quality and Testing

**Backend**

```bash
cd backend
py -m pytest tests/test_api.py -q --tb=line
```

**Frontend**

```bash
cd frontend
npm test
npm run build
```

**Release audit (8 December 2026)**

| Check | Result |
| --- | --- |
| Automated tests | 17 passed, 0 failed, 1 skipped, 2 blocked |
| Lighthouse performance | 96 |
| Lighthouse accessibility | 98 |
| Lighthouse best practices | 100 |
| Lighthouse SEO | 100 |

Lighthouse was run on the production Vite preview. The skipped test is the mobile Playwright journey. Locust load testing and the Docker image build were not executed in this audit because of local environment constraints. Full details are in [`TEST_REPORT.md`](TEST_REPORT.md) and [`MONITORING_REPORT.md`](MONITORING_REPORT.md).

## 12. Project Structure

```
EventScribeAI/
├── backend/            FastAPI app, retrieval, providers, export engine
├── frontend/           React + Vite interface
├── docs/               Academic notes (ACADEMIC.md)
├── notebooks/          LoRA fine-tuning experiment (not used by the API)
├── sample_documents/   Example uploads for trying the pipeline
├── testing/            Test assets
├── monitoring/         Monitoring setup
├── .github/workflows/  CI
├── docker-compose.yml  Local container setup
├── render.yaml         Render Blueprint (backend)
├── vercel.json         Vercel config (frontend)
├── PROGRESS.md         Build progress log
├── TEST_REPORT.md      Release audit
└── MONITORING_REPORT.md
```

## 13. Known Limitations

Documented openly, because a trustworthy tool should say what it cannot do.

- **Scanned PDFs** without a text layer are not read, and there is no OCR step.
- **Mock mode** drafts still begin each section with the recorded title, date, and venue. In testing, the Groq sample repeated a demonstration across short sections.
- **LoRA notebook** is an academic experiment. It has not been trained and its adapter is not connected to the API.
- **React Router 6** has published advisories fixed in 7.x. The app does not use server-side rendering, and sign-in redirects accept only same-origin paths. The router has not yet been upgraded to v7.
- **Ephemeral hosting** cannot be treated as durable storage for this SQLite-based design.
- **Load testing and Docker image build** were not executed in the release audit.

## 14. Team

Prasad V Potluri Siddhartha Institute of Technology, Vijayawada.

- Parakala Lakshmi Hariti
- Nelakuditi Varshini
- Pulapa HimaSri
- Penugonda VijayaBaby
- Santhoshini Vaishnavi

---

<div align="center">

Built so that every sentence in a report can be traced back to evidence.

</div>
