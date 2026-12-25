"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env from backend/.env or project root .env
BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Centralized settings with safe local defaults."""

    APP_NAME: str = "TCS AI Hackathon Starter"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database: defaults to local SQLite; override with PostgreSQL URL in .env
    DATABASE_URL: str = "sqlite:///./hackathon.db"

    # AI / LLM Settings
    LLM_PROVIDER: str = "mock"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "mock-llm-v1"
    LLM_BASE_URL: str = ""
    LLM_TEMPERATURE: float = 0.2
    LLM_TIMEOUT_SECONDS: int = 30

    # Google Gemini Settings (read from backend/.env; never exposed to frontend)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = ""

    # Privacy & Retention
    RETAIN_FULL_EMAIL_BODY: bool = False

    # External Threat Intelligence (optional keys; never expose to frontend)
    PHISHTANK_API_KEY: str = ""
    URLHAUS_AUTH_KEY: str = ""
    OPENPHISH_FEED_URL: str = "https://openphish.com/feed.txt"
    REPORTING_API_TOKEN: str = ""
    EXTENSION_AUTH_SECRET: str = "phishguard-dev-session-secret-change-in-prod"

    # RAG Settings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
