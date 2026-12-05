from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .routers import analytics, auth, documents, events, exports, reports, settings as settings_router, templates, verification
from .services.seed import seed_demo_data
from .services.template_service import seed_builtin_templates


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_builtin_templates()
    seed_demo_data(force=False)
    yield


app = FastAPI(
    title="EventScribe AI API",
    description="Intelligent Automated Institutional Report Generation System using AI and RAG",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve charts & uploaded image thumbnails under /api/data
app.mount("/api/data", StaticFiles(directory=str(settings.data_path)), name="data")

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(documents.router)
app.include_router(verification.router)
app.include_router(analytics.router)
app.include_router(templates.router)
app.include_router(reports.router)
app.include_router(exports.router)
app.include_router(settings_router.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "eventscribe-ai-backend"}
