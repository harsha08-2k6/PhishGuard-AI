"""SQLAlchemy database engine, session management, and initialization."""

import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger("hackathon_app")
settings = get_settings()

connect_args = {"check_same_thread": False} if settings.is_sqlite else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create database tables if they do not exist."""
    # Import models so Base.metadata registers all tables
    from app.models import analysis, org_models, record  # noqa: F401

    Base.metadata.create_all(bind=engine)
    # Safely add new columns if upgrading an existing local SQLite DB
    if settings.is_sqlite:
        with engine.begin() as conn:
            cols = {row[1] for row in conn.execute(text("PRAGMA table_info(email_reports)"))}
            if cols:
                if "source_channel" not in cols:
                    conn.execute(text("ALTER TABLE email_reports ADD COLUMN source_channel VARCHAR(40) NOT NULL DEFAULT 'web_portal'"))
                if "reported_url" not in cols:
                    conn.execute(text("ALTER TABLE email_reports ADD COLUMN reported_url VARCHAR(500) NOT NULL DEFAULT ''"))
                if "page_title" not in cols:
                    conn.execute(text("ALTER TABLE email_reports ADD COLUMN page_title VARCHAR(300) NOT NULL DEFAULT ''"))
                if "report_type" not in cols:
                    conn.execute(text("ALTER TABLE email_reports ADD COLUMN report_type VARCHAR(20) NOT NULL DEFAULT 'EMAIL'"))
    logger.info("Database initialized (%s).", "SQLite" if settings.is_sqlite else "PostgreSQL")


def check_db_connection() -> bool:
    """Verify database connectivity with a lightweight query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.error("Database connection check failed: %s", exc)
        return False
