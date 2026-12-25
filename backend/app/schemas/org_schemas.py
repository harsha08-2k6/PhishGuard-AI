"""Pydantic schemas for organisational PhishGuard AI endpoints."""

from typing import List, Optional

from pydantic import BaseModel, Field


class ReportCreateRequest(BaseModel):
    reported_by_user_id: Optional[str] = None
    sender_email: str = Field(default="", max_length=255)
    display_name: str = Field(default="", max_length=200)
    reply_to: str = Field(default="", max_length=255)
    subject: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=50000)
    headers: str = Field(default="", max_length=20000)
    use_llm: bool = Field(default=True)


class CampaignStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="NEW | UNDER_INVESTIGATION | CONFIRMED | FALSE_POSITIVE | RESOLVED")


class AlertCreateRequest(BaseModel):
    campaign_id: Optional[str] = None
    title: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=5, max_length=4000)
    severity: str = Field(default="HIGH", description="LOW | MEDIUM | HIGH | CRITICAL")
    shared_indicators: List[str] = Field(default_factory=list)
    recommended_steps: List[str] = Field(default_factory=list)
    created_by: str = Field(default="Security Administrator", max_length=120)


class AlertStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="ACTIVE | ACKNOWLEDGED | RESOLVED")


class AnalyzeUrlRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2000)
    page_title: str = Field(default="", max_length=300)
    use_llm: bool = Field(default=True)


class ReportUrlRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2000)
    page_title: str = Field(default="", max_length=300)
    source_channel: str = Field(default="browser_extension", max_length=40)
    use_llm: bool = Field(default=True)


class ExtensionAuthRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
