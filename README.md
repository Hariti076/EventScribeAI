# EventScribe AI

EventScribe AI turns an academic event and its uploaded documents into an evidence-grounded institutional report. Organizers verify extracted facts, review analytics, choose a template, edit the draft, and export PDF, DOCX, HTML, or a documentation ZIP.

The production writer is GroqCloud `openai/gpt-oss-120b`. Mock mode generates a stamped draft without an API call. Ollama is available as a local alternative. A separate LoRA notebook is included for an academic experiment and is not used by the API.

## Links

The QR code opens the live app. On 8 December 2026 the app, the repository, the health check, and the API docs each returned HTTP 200.

![QR code for the live app](docs/screenshots/qr.png)

- Live app: https://eventscribeai.vercel.app
- Repository: https://github.com/Hariti076/EventScribeAI
- API: https://eventscribe-ai-backend.onrender.com
- Health check: https://eventscribe-ai-backend.onrender.com/api/health
- API docs: https://eventscribe-ai-backend.onrender.com/docs

## Screenshots

![Landing page](docs/screenshots/landing.png)

![Sign in](docs/screenshots/sign-in.png)

![Workspace dashboard](docs/screenshots/dashboard.png)

![Report editor](docs/screenshots/editor.png)

## Features

- Accounts, sessions, and per-user events, documents, and reports
- Document upload, extraction, FAISS retrieval, and a verification center
- Attendance and feedback analytics with charts
- Fifteen standard templates, college-template upload, and custom templates
- Content editor, Format Studio, and final preview
- PDF, DOCX, HTML, and ZIP export
- Report archive

## Technology

| Layer | Choice |
| --- | --- |
| Interface | React 18, Vite, React Router |
| API | Python 3.12, FastAPI |
| Database | SQLite |
| Retrieval | FAISS and `sentence-transformers/all-MiniLM-L6-v2` |
| Production model | GroqCloud `openai/gpt-oss-120b` |
| Documents | HTML/CSS, Playwright or Edge PDF, ReportLab fallback, python-docx |

The browser calls FastAPI. FastAPI stores users, events, chunks, and reports in SQLite, keeps one FAISS index per event, and asks the active provider to write each template section from retrieved evidence. College reference files supply structure only and are not added to an event index.

## Local setup

Python 3.12 and Node.js 20 are the versions used for the release build. Copy the example environment file when you want to override the defaults:

```powershell
Copy-Item .env.example .env
```

Mock mode needs no API key. For GroqCloud, set `GROQ_API_KEY` in `.env` or save it in Settings. The key stays on the backend. Set `JWT_SECRET` before any shared deployment. The development default is only for this machine.

Backend:

```powershell
cd backend
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload --port 8000
```

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Vite development server proxies `/api` to http://127.0.0.1:8000, so `VITE_API_URL` can stay empty during local development. A production build reads `VITE_API_URL` at build time and does not use that proxy.

Local demo accounts are created only when `EVENTSCRIBE_ENV=development`:

- `organizer@eventscribe.local` / `demo1234`
- `admin@eventscribe.local` / `admin1234`

Sample uploads are in `sample_documents/`.

## Tests

From `backend`:

```powershell
py -m pytest tests/test_api.py -q --tb=line
```

From `frontend`:

```powershell
npm test
npm run build
```

Release audit on 8 December 2026: 17 passed, 0 failed, 1 skipped, 2 blocked. Production Lighthouse on the Vite preview was performance 96, accessibility 98, best practices 100, and SEO 100. The skipped test is the mobile Playwright journey. Locust was blocked by Windows Application Control, and the Docker image was not built because Docker is not installed. Details are in `TEST_REPORT.md`. Academic notes are in `docs/ACADEMIC.md`.

## Deployment

Do not deploy the frontend by itself and expect report generation to work. Vercel serves the React app. The FastAPI process needs its own host.

### Vercel

Import this repository. Use these settings:

| Setting | Value |
| --- | --- |
| Root directory | Repository root |
| Framework | Vite |
| Install command | `npm install --prefix frontend` |
| Build command | `npm run build --prefix frontend` |
| Output directory | `frontend/dist` |

`vercel.json` already sets the install command, build command, output directory, and the SPA rewrite that sends direct URLs such as `/dashboard` to `index.html`.

Set this environment variable before the build:

| Name | Value |
| --- | --- |
| `VITE_API_URL` | Public backend origin, with no trailing slash, for example `https://your-api.example.com` |

Leave it unset only for local `npm run dev`. A production build with an empty value calls `/api` on the Vercel domain, where FastAPI is not running.

### Render backend

`render.yaml` describes a Docker web service. In the Render dashboard, create a Blueprint from this repository, or create a Web Service with these settings:

| Setting | Value |
| --- | --- |
| Root directory | Repository root |
| Runtime | Docker |
| Dockerfile path | `backend/Dockerfile` |
| Docker context | `backend` |
| Plan | Starter or higher. A persistent disk is not available on the free plan. |
| Health check path | `/api/health` |
| Disk mount | `/var/data` |
| Start command | The image command. It listens on `$PORT`, or port 8000 when `PORT` is unset. |

Set these environment variables in Render. Do not commit the secret values.

| Name | Value |
| --- | --- |
| `LLM_PROVIDER` | `groq` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_API_KEY` | GroqCloud key from the host secret store |
| `EVENTSCRIBE_ENV` | `production`. This disables demo accounts and the sample event. |
| `JWT_SECRET` | Unique secret of at least 32 characters. The Blueprint generates one. |
| `CORS_ORIGINS` | The exact Vercel origin, for example `https://your-project.vercel.app`. Add more origins separated by commas. |
| `DATA_DIR` | `/var/data` |
| `SQLITE_PATH` | `/var/data/eventscribe.db` |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` |

`GET /api/health` returns `{"status":"ok","service":"eventscribe-ai-backend"}`. Interactive API docs are at `/docs`.

SQLite, uploaded documents, generated reports, charts, and FAISS indexes are files under `DATA_DIR`. Render must keep that directory on the mounted disk. An ephemeral container disk loses them when the instance stops. This release does not replace SQLite. A local process can still run with:

```powershell
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Known limitations

- Each mock section still begins with the recorded title, date, and venue. The Groq sample measured during testing repeats a demonstration across short sections.
- React Router 6 has published advisories whose fixed release is 7.18.x. This app does not use server-side rendering. Sign-in accepts only a same-origin path after login, and it rejects protocol-relative URLs and backslashes. The router package was not upgraded to v7.
- `npm audit` reports those React Router advisories. No critical advisory was reported for the production frontend dependencies.
- Scanned PDFs without a text layer are not read.
- The LoRA notebook has not been trained, and its adapter is not connected to the API.
- Locust and the Docker image build were not executed in the release audit.
- Cloud hosts with an ephemeral disk cannot be treated as durable storage for this SQLite application.
