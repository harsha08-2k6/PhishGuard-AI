"""Unified browser extension routes for Website, Gmail, and Outlook Web analysis & reporting."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.routes.org_routes import _verify_extension_token
from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.dependencies import get_db, get_settings
from app.models.org_models import AnalysisPreview
from app.schemas.common import ApiResponse
from app.services.email_parser import extract_domain_from_url, parse_email_fields
from app.services.investigation_service import (
    create_email_analysis_preview,
    create_website_analysis_preview,
    get_extension_analysis,
    submit_and_investigate_report,
)

router = APIRouter(prefix="/extension", tags=["Browser Extension"])


class WebsiteDomSignals(BaseModel):
    page_title: str = Field(default="", max_length=300)
    meta_description: str = Field(default="", max_length=400)
    has_password_field: bool = Field(default=False)
    form_actions: List[str] = Field(default_factory=list)
    external_links: List[str] = Field(default_factory=list)
    visible_text_excerpt: str = Field(default="", max_length=1200)
    login_indicators: List[str] = Field(default_factory=list)


class ExtensionWebsiteRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2000)
    page_title: str = Field(default="", max_length=300)
    source: str = Field(default="browser_extension", max_length=40)
    use_llm: bool = Field(default=True)
    analysis_id: Optional[str] = Field(default=None, description="Optional preview analysis_id to link when reporting")
    dom_signals: Optional[WebsiteDomSignals] = Field(default=None)


class ExtensionLinkItem(BaseModel):
    href: str = Field(default="", max_length=2000)
    display_text: str = Field(default="", max_length=500)


class ExtensionEmailRequest(BaseModel):
    sender_email: str = Field(default="", max_length=255)
    display_name: str = Field(default="", max_length=200)
    reply_to: str = Field(default="", max_length=255)
    subject: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=50000)
    headers: str = Field(default="", max_length=20000)
    extracted_links: List[ExtensionLinkItem] = Field(default_factory=list)
    attachments_metadata: List[Dict[str, Any]] = Field(default_factory=list)
    source: str = Field(default="gmail", description="gmail | outlook | browser_extension")
    use_llm: bool = Field(default=True)
    analysis_id: Optional[str] = Field(default=None)


def _resolve_user_id(authorization: Optional[str], db: Session, settings: Settings) -> Optional[str]:
    if not authorization:
        return None
    user = _verify_extension_token(authorization, db, settings.EXTENSION_AUTH_SECRET)
    if user is None:
        raise AppError("Invalid or expired extension authentication token.", status_code=401, code="INVALID_TOKEN")
    return user.id


def _build_parsed_extension_email(payload: ExtensionEmailRequest):
    # Append extracted anchor links as safe HTML fragments if not already present in plain body
    body_text = payload.body or ""
    if payload.extracted_links and "<a " not in body_text.lower():
        anchor_html = "\n".join(
            f'<a href="{lnk.href}">{lnk.display_text or lnk.href}</a>'
            for lnk in payload.extracted_links
            if lnk.href.lower().startswith(("http://", "https://"))
        )
        if anchor_html:
            body_text = f"<p>{body_text}</p>\n{anchor_html}"

    return parse_email_fields(
        sender_email=payload.sender_email,
        display_name=payload.display_name,
        reply_to=payload.reply_to,
        subject=payload.subject,
        body=body_text,
        headers=payload.headers,
        attachments_metadata=payload.attachments_metadata,
    )


@router.post("/analyse/website", response_model=ApiResponse[Dict[str, Any]])
def extension_analyse_website(
    payload: ExtensionWebsiteRequest,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Analyse a website URL and store a preview record for new-tab rendering."""
    clean_url = payload.url.strip()
    if not clean_url.lower().startswith(("http://", "https://")):
        raise AppError("URL must start with http:// or https://.", status_code=422, code="INVALID_URL")

    user_id = _resolve_user_id(authorization, db, settings)
    result = create_website_analysis_preview(
        url=clean_url,
        page_title=payload.page_title.strip(),
        source=payload.source or "browser_extension",
        user_id=user_id,
        db=db,
        settings=settings,
        use_llm=payload.use_llm,
        dom_signals=payload.dom_signals.model_dump() if payload.dom_signals else None,
    )
    return ApiResponse(success=True, message="Website analysis completed.", data=result)


@router.post("/report/website", response_model=ApiResponse[Dict[str, Any]], status_code=201)
def extension_report_website(
    payload: ExtensionWebsiteRequest,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Submit a website report to the SOC database and run campaign correlation."""
    clean_url = payload.url.strip()
    if not clean_url.lower().startswith(("http://", "https://")):
        raise AppError("URL must start with http:// or https://.", status_code=422, code="INVALID_URL")

    user_id = _resolve_user_id(authorization, db, settings)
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
        reported_by_user_id=user_id,
        use_llm=payload.use_llm,
        source_channel=payload.source or "browser_extension",
        report_type="WEBSITE",
        reported_url=clean_url,
        page_title=payload.page_title.strip(),
    )

    if payload.analysis_id:
        preview = db.query(AnalysisPreview).filter(AnalysisPreview.id == payload.analysis_id).first()
        if preview:
            preview.promoted_report_id = result["report_id"]
            db.commit()

    return ApiResponse(success=True, message="Website report submitted to SOC.", data=result)


@router.post("/analyse/email", response_model=ApiResponse[Dict[str, Any]])
def extension_analyse_email(
    payload: ExtensionEmailRequest,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Analyse an email extracted from Gmail or Outlook Web and store a preview for new-tab rendering."""
    if not any([payload.sender_email.strip(), payload.subject.strip(), payload.body.strip()]):
        raise AppError("Extracted email has no sender, subject, or body.", status_code=422, code="EMPTY_EMAIL")

    user_id = _resolve_user_id(authorization, db, settings)
    parsed = _build_parsed_extension_email(payload)
    result = create_email_analysis_preview(
        parsed=parsed,
        source=payload.source or "browser_extension",
        user_id=user_id,
        db=db,
        settings=settings,
        use_llm=payload.use_llm,
    )
    return ApiResponse(success=True, message="Email analysis completed.", data=result)


@router.post("/report/email", response_model=ApiResponse[Dict[str, Any]], status_code=201)
def extension_report_email(
    payload: ExtensionEmailRequest,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Submit an extracted Gmail/Outlook email to the SOC database and run campaign correlation."""
    if not any([payload.sender_email.strip(), payload.subject.strip(), payload.body.strip()]):
        raise AppError("Extracted email has no sender, subject, or body.", status_code=422, code="EMPTY_EMAIL")

    user_id = _resolve_user_id(authorization, db, settings)
    parsed = _build_parsed_extension_email(payload)
    result = submit_and_investigate_report(
        parsed=parsed,
        db=db,
        settings=settings,
        reported_by_user_id=user_id,
        use_llm=payload.use_llm,
        source_channel=payload.source or "browser_extension",
        report_type="EMAIL",
    )

    if payload.analysis_id:
        preview = db.query(AnalysisPreview).filter(AnalysisPreview.id == payload.analysis_id).first()
        if preview:
            preview.promoted_report_id = result["report_id"]
            db.commit()

    return ApiResponse(success=True, message="Email report submitted to SOC.", data=result)


@router.get("/analysis/{analysis_id}", response_model=ApiResponse[Dict[str, Any]])
def extension_get_analysis(analysis_id: str, db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    """Fetch a website or email analysis by ID for the dedicated React report tab."""
    data = get_extension_analysis(analysis_id, db)
    if data is None:
        raise NotFoundError("Analysis", analysis_id)
    return ApiResponse(success=True, message="Analysis retrieved.", data=data)
