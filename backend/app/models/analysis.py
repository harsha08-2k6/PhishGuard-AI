"""SQLAlchemy model for PhishGuard AI email investigation history."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EmailAnalysis(Base):
    """Stores investigation metadata and structured findings without raw email bodies or secrets."""

    __tablename__ = "email_analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_address: Mapped[str] = mapped_column(String(255), default="", nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    classification: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    findings_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
