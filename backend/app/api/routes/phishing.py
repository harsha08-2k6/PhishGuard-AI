"""PhishGuard AI FastAPI routes for email investigation, history, and statistics."""

import json
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError
from app.dependencies import get_db, get_settings
from app.repositories.analysis_repository import analysis_repo
from app.schemas.common import ApiResponse
from app.schemas.phishing import AnalyzeEmailRequest, AnalysisSummaryItem
from app.services.email_parser import parse_email_fields, parse_raw_eml
from app.services.investigation_service import run_phishing_investigation

router = APIRouter(prefix="/v1", tags=["PhishGuard AI"])

MAX_EML_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


@router.post("/analyze-email", response_model=ApiResponse[Dict[str, Any]])
def analyze_email(
    payload: AnalyzeEmailRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Analyze structured email fields for phishing indicators and explainable evidence."""
    if not any([payload.sender_email.strip(), payload.subject.strip(), payload.body.strip()]):
        raise AppError("At least one of sender_email, subject, or body must be provided.", status_code=422, code="EMPTY_EMAIL")

    parsed = parse_email_fields(
        sender_email=payload.sender_email,
        display_name=payload.display_name,
        reply_to=payload.reply_to,
        subject=payload.subject,
        body=payload.body,
        headers=payload.headers,
    )
    report = run_phishing_investigation(parsed=parsed, db=db, settings=settings, use_llm=payload.use_llm)
    return ApiResponse(success=True, message="Email investigation completed.", data=report)


@router.post("/analyze-eml", response_model=ApiResponse[Dict[str, Any]])
async def analyze_eml(
    file: UploadFile = File(...),
    use_llm: bool = Form(default=True),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[Dict[str, Any]]:
    """Safely parse and investigate an uploaded .eml file (never executes attachments)."""
    filename = (file.filename or "").lower()
    if not filename.endswith(".eml"):
        raise AppError("Only .eml files are accepted.", status_code=400, code="INVALID_FILE_TYPE")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise AppError("Uploaded .eml file is empty.", status_code=400, code="EMPTY_FILE")
    if len(raw_bytes) > MAX_EML_SIZE_BYTES:
        raise AppError("Uploaded .eml file exceeds 2 MB limit.", status_code=413, code="FILE_TOO_LARGE")

    parsed = parse_raw_eml(raw_bytes)
    report = run_phishing_investigation(parsed=parsed, db=db, settings=settings, use_llm=use_llm)
    return ApiResponse(success=True, message=".eml investigation completed.", data=report)


@router.get("/history", response_model=ApiResponse[List[AnalysisSummaryItem]])
def get_history(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> ApiResponse[List[AnalysisSummaryItem]]:
    """Return stored investigation history summaries."""
    rows = analysis_repo.list_analyses(db, skip=skip, limit=min(limit, 200))
    items = [
        AnalysisSummaryItem(
            analysis_id=r.id,
            sender_address=r.sender_address,
            subject=r.subject,
            classification=r.classification,
            risk_score=r.risk_score,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return ApiResponse(success=True, message=f"Retrieved {len(items)} analysis record(s).", data=items)


@router.get("/history/{analysis_id}", response_model=ApiResponse[Dict[str, Any]])
def get_history_detail(
    analysis_id: str,
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, Any]]:
    """Return full investigation findings for a stored analysis ID."""
    record = analysis_repo.get_by_id(db, analysis_id)
    if record is None:
        raise NotFoundError("EmailAnalysis", analysis_id)

    findings = json.loads(record.findings_json)
    return ApiResponse(
        success=True,
        message="Analysis retrieved.",
        data={
            "analysis_id": record.id,
            "created_at": record.created_at,
            **findings,
        },
    )


@router.get("/statistics", response_model=ApiResponse[Dict[str, Any]])
def get_statistics(db: Session = Depends(get_db)) -> ApiResponse[Dict[str, Any]]:
    """Return real aggregated dashboard statistics from SQLite."""
    stats = analysis_repo.get_statistics(db)
    return ApiResponse(success=True, message="Statistics retrieved.", data=stats)
