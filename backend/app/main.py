"""FastAPI application entry point for HireWise AI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import candidates, dashboard, jobs, screening
from app.core.config import ensure_data_directories, get_settings
from app.db.database import init_db

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize runtime directories and SQLite database tables on startup."""
    ensure_data_directories()
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Intelligent Candidate Screening and Recruitment Automation System "
        "powered by FastAPI, SQLite, Google Gemini, LangChain, and LangGraph."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register REST API routers under /api
app.include_router(dashboard.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(candidates.router, prefix="/api")
app.include_router(screening.router, prefix="/api")


@app.get("/health", tags=["Health"])
def health_check():
    """Quick health endpoint for verifying backend status and Gemini configuration."""
    current = get_settings()
    return {
        "status": "ok",
        "app": current.app_name,
        "version": current.app_version,
        "gemini_configured": current.is_gemini_configured,
        "model": current.gemini_model,
    }


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Welcome to HireWise AI API. Visit /docs for interactive API documentation.",
        "docs_url": "/docs",
    }
