# EventScribe AI — Intelligent Automated Report Generation System

EventScribe AI turns event briefs, schedules, attendance sheets, feedback surveys, and photographs into a verified dataset, then generates evidence-grounded institutional reports (DOCX, PDF, and Complete Documentation ZIP) using FAISS RAG, deterministic Python analytics, and configurable GroqCloud, Ollama Local AI, or Mock generation.

## Architecture & Tech Stack

- **Frontend:** React 18 + Vite, plain CSS with design tokens, `react-router-dom`, `lucide-react`
- **Backend:** Python + FastAPI + Pydantic v2 + SQLite3
- **RAG & Embeddings:** Per-event **FAISS** (`faiss-cpu`) rebuilt from SQLite chunks + `sentence-transformers/all-MiniLM-L6-v2`
- **Analytics & Charts:** `pandas`, `vaderSentiment`, `matplotlib`, `imagehash`
- **LLM Integration:** `LLMProvider` interface supporting **GroqCloud API** (`https://api.groq.com/openai/v1`, default `openai/gpt-oss-120b`, dynamic model discovery, PII masking, rate-limit backoff, token/cost logging), **Ollama Local AI** (`llama3.2:latest`), and free deterministic **Mock Mode** (stamped `MOCK OUTPUT – NOT AI GENERATED`)
- **Exports:** `python-docx` (DOCX), HTML report rendering with Playwright/Edge PDF and a ReportLab fallback, Complete Documentation ZIP, and admin-only Workspace Backup/Restore ZIP
- **Templates:** 15 standard templates, college DOCX/PDF/HTML/TXT upload, and custom template creation. Selected template sections and layout are copied into the report format at generation time. Format Studio edits persist without regenerating the report text.

## Local Installation & Execution

### 1. Environment Configuration
Copy `.env.example` to `.env` if you want custom settings (by default, Mock Mode runs locally with zero API keys required):
```powershell
Copy-Item .env.example .env
```

### 2. Backend Setup (FastAPI + SQLite + FAISS)
```powershell
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On first startup, EventScribe AI initializes SQLite, seeds 15 standard report templates, and loads a synthetic sample workshop for the local organizer account. Sign in is required. Each account sees only its own events, documents, and reports. Public pages are the landing page, Sign In, and Sign Up. College template uploads and custom templates stay with the account that created them.

### 3. Frontend Setup (React + Vite)
Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Running Backend Integration Tests
From the repository root:
```powershell
python -m pytest backend/tests/test_api.py -v
```

## Sample Documents for Manual Testing
Uploadable sample files are included under `sample_documents/` (`seminar_brief.txt`, `attendance_sample.csv`, `feedback_sample.csv`).

## Deployment Notes (Free Tier)
- **Frontend (Vercel):** Uses `vercel.json` (`frontend/dist`). Set `VITE_API_URL` in Vercel environment variables to your Render backend URL.
- **Backend (Render):** Uses `render.yaml` + `backend/Dockerfile` (CPU-only PyTorch). Note that Render's free tier uses an ephemeral filesystem — use **Settings → Download Workspace Backup (.zip)** and **Restore Backup** to persist SQLite data and uploads across restarts.
- **Limitations:** Scanned image-only PDFs without an embedded text layer require OCR (Tesseract binary), which is excluded from the MVP free-tier bundle; upload text-based PDFs, DOCX, TXT, CSV/XLSX, or JPG/PNG photos.
