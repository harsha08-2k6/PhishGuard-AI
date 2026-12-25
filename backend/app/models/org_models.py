"""SQLite ORM models for PhishGuard AI organisational threat intelligence."""

from datetime import datetime, timezone
from typing import List, Optional
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Demo organisational users (Employee / Security Administrator)."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(30), default="employee", nullable=False)  # employee | admin
    department: Mapped[str] = mapped_column(String(80), default="General", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    reports: Mapped[List["EmailReport"]] = relationship("EmailReport", back_populates="reporter")


class EmailReport(Base):
    """Employee-submitted suspicious email report (avoids retaining full body by default)."""

    __tablename__ = "email_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    reported_by_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    sender_address: Mapped[str] = mapped_column(String(255), default="", nullable=False, index=True)
    sender_domain: Mapped[str] = mapped_column(String(255), default="", nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    reply_to_address: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    subject: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    body_preview: Mapped[str] = mapped_column(String(240), default="", nullable=False)
    retained_body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_channel: Mapped[str] = mapped_column(
        String(40), default="web_portal", nullable=False, index=True
    )  # web_portal | browser_extension | gmail | outlook | eml_upload
    report_type: Mapped[str] = mapped_column(
        String(20), default="EMAIL", nullable=False, index=True
    )  # EMAIL | WEBSITE
    reported_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    page_title: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    investigation_status: Mapped[str] = mapped_column(
        String(30), default="COMPLETED", nullable=False, index=True
    )  # PENDING | COMPLETED | REVIEWED
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)

    reporter: Mapped[Optional[User]] = relationship("User", back_populates="reports")
    analysis: Mapped[Optional["AnalysisResult"]] = relationship(
        "AnalysisResult", back_populates="report", uselist=False, cascade="all, delete-orphan"
    )
    indicators: Mapped[List["ExtractedIndicator"]] = relationship(
        "ExtractedIndicator", back_populates="report", cascade="all, delete-orphan"
    )
    campaign_links: Mapped[List["CampaignReport"]] = relationship(
        "CampaignReport", back_populates="report", cascade="all, delete-orphan"
    )


class AnalysisResult(Base):
    """Structured investigation findings linked 1:1 to an EmailReport."""

    __tablename__ = "analysis_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("email_reports.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    classification: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    intent: Mapped[str] = mapped_column(String(80), default="unknown_intent", nullable=False)
    findings_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    report: Mapped[EmailReport] = relationship("EmailReport", back_populates="analysis")


class ExtractedIndicator(Base):
    """Observable domain/URL/identity indicators extracted from a report for cross-email correlation."""

    __tablename__ = "extracted_indicators"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("email_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    indicator_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # sender_domain | url_domain | reply_to_domain | ip_host | lookalike_domain
    indicator_value: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    is_suspicious: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    evidence_note: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    report: Mapped[EmailReport] = relationship("EmailReport", back_populates="indicators")


class Campaign(Base):
    """Coordinated phishing campaign detected across multiple related reports."""

    __tablename__ = "campaigns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="NEW", nullable=False, index=True
    )  # NEW | UNDER_INVESTIGATION | CONFIRMED | FALSE_POSITIVE | RESOLVED
    risk_level: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)  # LOW | MEDIUM | HIGH | CRITICAL
    shared_indicators_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    related_sender_domains_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    related_url_domains_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    first_reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    latest_reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    report_links: Mapped[List["CampaignReport"]] = relationship(
        "CampaignReport", back_populates="campaign", cascade="all, delete-orphan"
    )
    alerts: Mapped[List["SecurityAlert"]] = relationship("SecurityAlert", back_populates="campaign")


class CampaignReport(Base):
    """Many-to-many link between Campaigns and EmailReports."""

    __tablename__ = "campaign_reports"

    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), primary_key=True
    )
    report_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("email_reports.id", ondelete="CASCADE"), primary_key=True
    )
    matched_indicator: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    campaign: Mapped[Campaign] = relationship("Campaign", back_populates="report_links")
    report: Mapped[EmailReport] = relationship("EmailReport", back_populates="campaign_links")


class SecurityAlert(Base):
    """Organisational security alerts generated automatically or by Security Administrators."""

    __tablename__ = "security_alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)  # LOW | MEDIUM | HIGH | CRITICAL
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", nullable=False)  # ACTIVE | ACKNOWLEDGED | RESOLVED
    shared_indicators_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    recommended_steps_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    created_by: Mapped[str] = mapped_column(String(120), default="PhishGuard Correlation Engine", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)

    campaign: Mapped[Optional[Campaign]] = relationship("Campaign", back_populates="alerts")


class ThreatIntelSource(Base):
    """Tracks external threat intelligence provider status and refresh history."""

    __tablename__ = "threat_intel_sources"

    provider_name: Mapped[str] = mapped_column(String(50), primary_key=True)  # openphish | phishtank | urlhaus
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)  # phishing_feed | phishing_api | malware_api
    is_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    credentials_configured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    indicator_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_attempted_update: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_update: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, default="", nullable=False)


class ThreatIntelIndicator(Base):
    """Cached indicators imported from external feeds (e.g., OpenPhish)."""

    __tablename__ = "threat_intel_indicators"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    provider_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    indicator_type: Mapped[str] = mapped_column(String(30), nullable=False)  # url | domain
    indicator_value: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ThreatIntelMatch(Base):
    """Records live external threat intelligence matches for an EmailReport."""

    __tablename__ = "threat_intel_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("email_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider_name: Mapped[str] = mapped_column(String(50), nullable=False)
    match_category: Mapped[str] = mapped_column(String(40), nullable=False)  # phishing | malware_distribution
    matched_indicator: Mapped[str] = mapped_column(String(500), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AdminAuditLog(Base):
    """Audit trail for administrator actions (campaign reviews, alerts, feed refreshes)."""

    __tablename__ = "admin_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    target_id: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)


class AnalysisPreview(Base):
    """Temporary/non-reported analysis result for new-tab inspection before optional SOC reporting."""

    __tablename__ = "analysis_previews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    report_type: Mapped[str] = mapped_column(String(20), nullable=False)  # WEBSITE | EMAIL
    source: Mapped[str] = mapped_column(String(40), default="browser_extension", nullable=False)
    target_label: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    findings_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    reported_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    promoted_report_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
