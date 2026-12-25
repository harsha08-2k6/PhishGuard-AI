"""Pydantic schemas for PhishGuard AI endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AnalyzeEmailRequest(BaseModel):
    sender_email: str = Field(default="", max_length=255)
    display_name: str = Field(default="", max_length=200)
    reply_to: str = Field(default="", max_length=255)
    subject: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=50000)
    headers: str = Field(default="", max_length=20000)
    use_llm: bool = Field(default=True, description="Use configured LLM if credentials are available")


class AnalysisSummaryItem(BaseModel):
    analysis_id: str
    sender_address: str
    subject: str
    classification: str
    risk_score: int
    created_at: datetime


class InvestigationReportData(BaseModel):
    analysis_id: str
    created_at: datetime
    parsed_email: Dict[str, Any]
    classification: str
    risk_score: int
    score_note: str
    score_breakdown: List[Dict[str, Any]]
    semantic_analysis: Dict[str, Any]
    identity_analysis: Dict[str, Any]
    url_analysis: Dict[str, Any]
    relationship_graph: Dict[str, Any]
    ml_classification: Dict[str, Any]
    confirmed_observations: List[Dict[str, Any]]
    suspicious_signals: List[Dict[str, Any]]
    hypotheses: List[Dict[str, Any]]
    conflicting_evidence: List[Dict[str, str]]
    unavailable_information: List[Dict[str, str]]
    explanation: Dict[str, Any]
