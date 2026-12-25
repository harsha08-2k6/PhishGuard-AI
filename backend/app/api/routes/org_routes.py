"""Organisational FastAPI routes for Reports, Campaigns, Dashboard, Alerts, and Demo Users."""

import hashlib
import hmac
import json
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.dependencies import get_db, get_settings
from app.models.org_models import (
    AdminAuditLog,
    AnalysisResult,
    Campaign,
    CampaignReport,
    EmailReport,
    SecurityAlert,
    User,
)
from app.repositories.org_repository import (
    VALID_ALERT_STATUSES,
    VALID_CAMPAIGN_STATUSES,
    ensure_demo_users,
    get_active_shield_summary,
    get_brandshield_intelligence,
    get_dashboard_summary,
    get_dashboard_trends,
    get_top_indicators,
    serialize_alert,
    serialize_campaign,
    serialize_report_summary,
)
from app.schemas.common import ApiResponse
from app.schemas.org_schemas import (
    AlertCreateRequest,
    AlertStatusUpdateRequest,
    AnalyzeUrlRequest,
    CampaignStatusUpdateRequest,
    ExtensionAuthRequest,
    ReportCreateRequest,
    ReportUrlRequest,
)
from app.services.email_parser import extract_domain_from_url, parse_email_fields, parse_raw_eml
from app.services.investigation_service import (
    analyze_url_preview,
    reanalyze_existing_report,
    submit_and_investigate_report,
)
from app.services.threat_intel_service import list_intel_sources, refresh_intel_source

router = APIRouter(prefix="/v1", tags=["Organisational Threat Intel"])


def _log_admin_action(db: Session, actor: str, action: str, target_id: str = "", details: str = "") -> None:
    db.add(AdminAuditLog(actor=actor, action=action, target_id=target_id, details=details[:1000]))
    db.commit()


def _issue_extension_token(user_id: str, secret: str) -> str:
    exp = int(time.time()) + 86400
    payload = f"{user_id}:{exp}"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def _verify_extension_token(authorization: Optional[str], db: Session, secret: str) -> Optional[User]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    parts = token.split(":")
    if len(parts) != 3:
        return None
    user_id, exp_str, sig = parts
    try:
        if int(exp_str) < int(time.time()):
            return None
    except ValueError:
        return None
    expected = hmac.new(secret.encode("utf-8"), f"{user_id}:{exp_str}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return db.query(User).filter(User.id == user_id).first()


MAX_EML_SIZE_BYTES = 2 * 1024 * 1024


# ---------------------------------------------------------------------------
# Demo Users & Extension Authentication
# ---------------------------------------------------------------------------
@router.post("/auth/token", response_model=ApiResponse[Dict[str, Any]])
def create_extension_token(
    payload: ExtensionAuthRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Issue a signed Bearer token for an organisational user."""
    ensure_demo_users(db)
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if user is None:
        raise AppError("User account not found.", status_code=401, code="AUTH_FAILED")
    token = _issue_extension_token(user.id, settings.EXTENSION_AUTH_SECRET)
    return ApiResponse(
        success=True,
        message="Authentication token issued.",
        data={
            "access_token": token,
            "token_type": "bearer",
            "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role},
        },
    )
@router.get("/users", response_model=ApiResponse[List[Dict[str, Any]]])
def list_demo_users(db: Session = Depends(get_db)) -> ApiResponse[List[Dict[str, Any]]]:
    users = ensure_demo_users(db)
    return ApiResponse(
        success=True,
        message="Demo users retrieved.",
        data=[
            {"id": u.id, "name": u.name, "email": u.email, "role": u.role, "department": u.department}
            for u in users
        ],
    )


# ---------------------------------------------------------------------------
# Email Reporting
# ---------------------------------------------------------------------------
@router.post("/reports", response_model=ApiResponse[Dict[str, Any]], status_code=201)
def create_report(
    payload: ReportCreateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    if not any([payload.sender_email.strip(), payload.subject.strip(), payload.body.strip()]):
        raise AppError("At least one of sender_email, subject, or body is required.", status_code=422, code="EMPTY_EMAIL")

    parsed = parse_email_fields(
        sender_email=payload.sender_email,
        display_name=payload.display_name,
        reply_to=payload.reply_to,
        subject=payload.subject,
        body=payload.body,
        headers=payload.headers,
    )
    result = submit_and_investigate_report(
        parsed=parsed,
        db=db,
        settings=settings,
        reported_by_user_id=payload.reported_by_user_id,
        use_llm=payload.use_llm,
    )
    return ApiResponse(success=True, message="Email report submitted and investigated.", data=result)


@router.post("/reports/upload", response_model=ApiResponse[Dict[str, Any]], status_code=201)
@router.post("/reports/eml", response_model=ApiResponse[Dict[str, Any]], status_code=201)
async def create_report_from_eml(
    file: UploadFile = File(...),
    reported_by_user_id: Optional[str] = Form(default=None),
    use_llm: bool = Form(default=True),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    filename = (file.filename or "").lower()
    if not filename.endswith(".eml"):
        raise AppError("Only .eml files are accepted.", status_code=400, code="INVALID_FILE_TYPE")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise AppError("Uploaded .eml file is empty.", status_code=400, code="EMPTY_FILE")
    if len(raw_bytes) > MAX_EML_SIZE_BYTES:
        raise AppError("Uploaded .eml file exceeds 2 MB limit.", status_code=413, code="FILE_TOO_LARGE")

    parsed = parse_raw_eml(raw_bytes)
    result = submit_and_investigate_report(
        parsed=parsed,
        db=db,
        settings=settings,
        reported_by_user_id=reported_by_user_id,
        use_llm=use_llm,
    )
    return ApiResponse(success=True, message=".eml report submitted and investigated.", data=result)


@router.get("/reports", response_model=ApiResponse[List[Dict[str, Any]]])
def list_reports(
    classification: Optional[str] = Query(default=None),
    investigation_status: Optional[str] = Query(default=None),
    source_channel: Optional[str] = Query(default=None),
    min_risk: Optional[int] = Query(default=None, ge=0, le=100),
    user_id: Optional[str] = Query(default=None),
    date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
) -> ApiResponse[List[Dict[str, Any]]]:
    query = db.query(EmailReport).outerjoin(AnalysisResult, EmailReport.id == AnalysisResult.report_id)
    if classification:
        query = query.filter(AnalysisResult.classification == classification.upper())
    if investigation_status:
        query = query.filter(EmailReport.investigation_status == investigation_status.upper())
    if source_channel:
        query = query.filter(EmailReport.source_channel == source_channel.lower())
    if min_risk is not None:
        query = query.filter(AnalysisResult.risk_score >= min_risk)
    if user_id:
        query = query.filter(EmailReport.reported_by_user_id == user_id)

    rows = query.order_by(EmailReport.created_at.desc()).limit(limit).all()
    if date:
        rows = [r for r in rows if r.created_at.strftime("%Y-%m-%d") == date]

    return ApiResponse(
        success=True,
        message=f"Retrieved {len(rows)} report(s).",
        data=[serialize_report_summary(r) for r in rows],
    )


@router.get("/reports/{report_id}", response_model=ApiResponse[Dict[str, Any]])
def get_report_detail(report_id: str, db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    report = db.query(EmailReport).filter(EmailReport.id == report_id).first()
    if report is None:
        raise NotFoundError("EmailReport", report_id)

    findings = json.loads(report.analysis.findings_json) if report.analysis else {}
    campaign_links = db.query(CampaignReport).filter(CampaignReport.report_id == report.id).all()

    return ApiResponse(
        success=True,
        message="Report retrieved.",
        data={
            "report_id": report.id,
            "analysis_id": report.analysis.id if report.analysis else None,
            "reporter_name": report.reporter.name if report.reporter else "Anonymous Employee",
            "source_channel": report.source_channel,
            "reported_url": report.reported_url,
            "page_title": report.page_title,
            "investigation_status": report.investigation_status,
            "body_preview": report.body_preview,
            "campaign_ids": [lnk.campaign_id for lnk in campaign_links],
            "created_at": report.created_at,
            **findings,
        },
    )


@router.get("/reports/{report_id}/analysis", response_model=ApiResponse[Dict[str, Any]])
@router.get("/analysis/{report_id}", response_model=ApiResponse[Dict[str, Any]])
def get_analysis_by_report(report_id: str, db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    return get_report_detail(report_id, db)


@router.post("/analyze-url", response_model=ApiResponse[Dict[str, Any]])
def analyze_website_url(
    payload: AnalyzeUrlRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Analyze a website URL without creating a duplicate report record."""
    clean_url = payload.url.strip()
    if not clean_url.lower().startswith(("http://", "https://")):
        raise AppError("URL must start with http:// or https://.", status_code=422, code="INVALID_URL")
    result = analyze_url_preview(
        url=clean_url,
        page_title=payload.page_title.strip(),
        db=db,
        settings=settings,
        use_llm=payload.use_llm,
    )
    return ApiResponse(success=True, message="URL analysis completed.", data=result)


@router.post("/reports/url", response_model=ApiResponse[Dict[str, Any]], status_code=201)
def report_suspicious_url(
    payload: ReportUrlRequest,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Submit and persist a suspicious URL report from the browser extension or future channels."""
    clean_url = payload.url.strip()
    if not clean_url.lower().startswith(("http://", "https://")):
        raise AppError("URL must start with http:// or https://.", status_code=422, code="INVALID_URL")

    auth_user = _verify_extension_token(authorization, db, settings.EXTENSION_AUTH_SECRET)
    if authorization and auth_user is None:
        raise AppError("Invalid or expired extension authentication token.", status_code=401, code="INVALID_TOKEN")

    domain = extract_domain_from_url(clean_url)
    parsed = parse_email_fields(
        sender_email=f"website@{domain}" if domain else "website@unknown.invalid",
        display_name=payload.page_title.strip() or domain,
        subject=payload.page_title.strip() or f"Reported website: {domain}",
        body=clean_url,
    )
    result = submit_and_investigate_report(
        parsed=parsed,
        db=db,
        settings=settings,
        reported_by_user_id=auth_user.id if auth_user else None,
        use_llm=payload.use_llm,
        source_channel=payload.source_channel or "browser_extension",
        reported_url=clean_url,
        page_title=payload.page_title.strip(),
    )
    return ApiResponse(success=True, message="URL report submitted and investigated.", data=result)


@router.post("/reports/{report_id}/reanalyze", response_model=ApiResponse[Dict[str, Any]])
def reanalyze_report(
    report_id: str,
    use_llm: bool = Query(default=True),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    report = db.query(EmailReport).filter(EmailReport.id == report_id).first()
    if report is None:
        raise NotFoundError("EmailReport", report_id)

    body_text = report.retained_body or report.body_preview
    parsed = parse_email_fields(
        sender_email=report.sender_address,
        display_name=report.display_name,
        reply_to=report.reply_to_address,
        subject=report.subject,
        body=body_text,
    )
    res = reanalyze_existing_report(report=report, parsed=parsed, db=db, settings=settings, use_llm=use_llm)
    return ApiResponse(success=True, message="Report re-analyzed.", data=res)


# ---------------------------------------------------------------------------
# Attack Campaigns
# ---------------------------------------------------------------------------
@router.get("/campaigns", response_model=ApiResponse[List[Dict[str, Any]]])
def list_campaigns(db: Session = Depends(get_db)) -> ApiResponse[List[Dict[str, Any]]]:
    rows = db.query(Campaign).order_by(Campaign.latest_reported_at.desc()).all()
    return ApiResponse(
        success=True,
        message=f"Retrieved {len(rows)} campaign(s).",
        data=[serialize_campaign(c, db) for c in rows],
    )


@router.get("/campaigns/{campaign_id}", response_model=ApiResponse[Dict[str, Any]])
def get_campaign_detail(campaign_id: str, db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if campaign is None:
        raise NotFoundError("Campaign", campaign_id)

    data = serialize_campaign(campaign, db)
    connected = db.query(EmailReport).filter(EmailReport.id.in_(data["report_ids"])).all() if data["report_ids"] else []
    data["connected_reports"] = [serialize_report_summary(r) for r in connected]
    return ApiResponse(success=True, message="Campaign retrieved.", data=data)


@router.patch("/campaigns/{campaign_id}/status", response_model=ApiResponse[Dict[str, Any]])
def update_campaign_status(
    campaign_id: str,
    payload: CampaignStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, Any]]:
    new_status = payload.status.strip().upper()
    if new_status not in VALID_CAMPAIGN_STATUSES:
        raise AppError(
            f"Invalid campaign status '{new_status}'. Allowed: {sorted(VALID_CAMPAIGN_STATUSES)}",
            status_code=422,
            code="INVALID_STATUS",
        )
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if campaign is None:
        raise NotFoundError("Campaign", campaign_id)

    campaign.status = new_status
    db.commit()
    db.refresh(campaign)
    _log_admin_action(db, actor="Security Administrator", action="UPDATE_CAMPAIGN_STATUS", target_id=campaign.id, details=f"status={new_status}")
    return ApiResponse(success=True, message="Campaign status updated.", data=serialize_campaign(campaign, db))


# ---------------------------------------------------------------------------
# Security Administrator Dashboard
# ---------------------------------------------------------------------------
@router.get("/dashboard/summary", response_model=ApiResponse[Dict[str, Any]])
def dashboard_summary(db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(success=True, message="Dashboard summary retrieved.", data=get_dashboard_summary(db))


@router.get("/dashboard/trends", response_model=ApiResponse[Dict[str, Any]])
def dashboard_trends(db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    return ApiResponse(success=True, message="Dashboard trends retrieved.", data=get_dashboard_trends(db))


@router.get("/dashboard/top-indicators", response_model=ApiResponse[List[Dict[str, Any]]])
def dashboard_top_indicators(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> ApiResponse[List[Dict[str, Any]]]:
    return ApiResponse(success=True, message="Top indicators retrieved.", data=get_top_indicators(db, limit=limit))


# ---------------------------------------------------------------------------
# Organisational Security Alerts
# ---------------------------------------------------------------------------
@router.get("/alerts", response_model=ApiResponse[List[Dict[str, Any]]])
def list_alerts(db: Session = Depends(get_db)) -> ApiResponse[List[Dict[str, Any]]]:
    rows = db.query(SecurityAlert).order_by(SecurityAlert.created_at.desc()).all()
    return ApiResponse(
        success=True,
        message=f"Retrieved {len(rows)} alert(s).",
        data=[serialize_alert(a) for a in rows],
    )


@router.post("/alerts", response_model=ApiResponse[Dict[str, Any]], status_code=201)
def create_alert(
    payload: AlertCreateRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, Any]]:
    alert = SecurityAlert(
        campaign_id=payload.campaign_id,
        title=payload.title,
        message=payload.message,
        severity=payload.severity.upper(),
        status="ACTIVE",
        shared_indicators_json=json.dumps(payload.shared_indicators),
        recommended_steps_json=json.dumps(payload.recommended_steps),
        created_by=payload.created_by,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return ApiResponse(success=True, message="Security alert created.", data=serialize_alert(alert))


@router.patch("/alerts/{alert_id}/status", response_model=ApiResponse[Dict[str, Any]])
def update_alert_status(
    alert_id: str,
    payload: AlertStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, Any]]:
    new_status = payload.status.strip().upper()
    if new_status not in VALID_ALERT_STATUSES:
        raise AppError(
            f"Invalid alert status '{new_status}'. Allowed: {sorted(VALID_ALERT_STATUSES)}",
            status_code=422,
            code="INVALID_STATUS",
        )
    alert = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    if alert is None:
        raise NotFoundError("SecurityAlert", alert_id)

    alert.status = new_status
    db.commit()
    db.refresh(alert)
    _log_admin_action(db, actor="Security Administrator", action="UPDATE_ALERT_STATUS", target_id=alert.id, details=f"status={new_status}")
    return ApiResponse(success=True, message="Alert status updated.", data=serialize_alert(alert))


# ---------------------------------------------------------------------------
# External Threat Intelligence Management
# ---------------------------------------------------------------------------
@router.get("/intelligence/sources", response_model=ApiResponse[List[Dict[str, Any]]])
def get_intelligence_sources(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[List[Dict[str, Any]]]:
    """Return real status of OpenPhish, PhishTank, and URLhaus sources."""
    return ApiResponse(success=True, message="Threat intelligence sources retrieved.", data=list_intel_sources(db, settings))


@router.post("/intelligence/sources/{source}/refresh", response_model=ApiResponse[Dict[str, Any]])
def refresh_intelligence_source(
    source: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Refresh an external threat intelligence source (e.g. openphish)."""
    try:
        result = refresh_intel_source(source, db, settings)
    except ValueError as exc:
        raise AppError(str(exc), status_code=404, code="UNKNOWN_INTEL_SOURCE") from exc
    _log_admin_action(db, actor="Security Administrator", action="REFRESH_INTEL_SOURCE", target_id=source, details=str(result))
    return ApiResponse(success=True, message=f"Refresh attempted for '{source}'.", data=result)


@router.get("/brandshield", response_model=ApiResponse[Dict[str, Any]])
def get_brandshield_dashboard(
    brand: Optional[str] = Query(default=None),
    detection_type: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, Any]]:
    """Return real BrandShield KPIs, lookalike/impersonation records, and inspected submissions."""
    data = get_brandshield_intelligence(
        db,
        brand=brand,
        detection_type=detection_type,
        risk_level=risk_level,
        search=search,
    )
    return ApiResponse(success=True, message="BrandShield intelligence retrieved.", data=data)


@router.get("/active-shield", response_model=ApiResponse[Dict[str, Any]])
def get_active_shield_dashboard(
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, Any]]:
    """Return real Active Shield background scan metrics and recent detections."""
    return ApiResponse(success=True, message="Active Shield telemetry retrieved.", data=get_active_shield_summary(db))


@router.get("/audit-logs", response_model=ApiResponse[List[Dict[str, Any]]])
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> ApiResponse[List[Dict[str, Any]]]:
    rows = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(limit).all()
    return ApiResponse(
        success=True,
        message=f"Retrieved {len(rows)} audit log(s).",
        data=[
            {
                "id": r.id,
                "actor": r.actor,
                "action": r.action,
                "target_id": r.target_id,
                "details": r.details,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    )
