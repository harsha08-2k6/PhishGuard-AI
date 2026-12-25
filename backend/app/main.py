"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import demo, extension_routes, health, org_routes, phishing, records
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.session import SessionLocal, init_db
from app.middleware.request_logger import RequestLoggerMiddleware
from app.repositories.org_repository import ensure_demo_users
from app.repositories.record_repository import project_repo, record_repo
from app.schemas.record import RecordCreate
from app.services.threat_intel_service import ensure_intel_sources

settings = get_settings()
logger = setup_logging(settings.LOG_LEVEL)


def _seed_initial_data() -> None:
    """Insert a sample record if the database is empty."""
    db = SessionLocal()
    try:
        ensure_demo_users(db)
        ensure_intel_sources(db, settings)
        project = project_repo.get_or_create_default(db)
        existing = record_repo.list_records(db, limit=1)
        if not existing:
            record_repo.create(
                db,
                RecordCreate(
                    title="Starter Kit Ready",
                    category="system",
                    status="active",
                    content="Sample record created automatically on first startup.",
                    metadata_json='{"source": "auto_seed"}',
                    project_id=project.id,
                ),
            )
            logger.info("Seeded initial starter record.")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables and seed starter data on startup."""
    init_db()
    _seed_initial_data()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Reusable full-stack AI hackathon starter API.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"^chrome-extension://.*$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggerMiddleware)

register_exception_handlers(app)

app.include_router(health.router, prefix="/api")
app.include_router(health.router, prefix="/api/v1")
app.include_router(extension_routes.router, prefix="/api")
app.include_router(org_routes.router, prefix="/api")
app.include_router(phishing.router, prefix="/api")
app.include_router(demo.router, prefix="/api")
app.include_router(records.router, prefix="/api")


@app.get("/", tags=["Root"])
def root() -> dict:
    """Root endpoint with quick links to Swagger docs and health check."""
    return {
        "app": settings.APP_NAME,
        "docs": "/docs",
        "health": "/api/health",
    }
