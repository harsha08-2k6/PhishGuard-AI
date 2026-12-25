"""Common Pydantic schemas and reusable API response wrapper."""

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Unified API response envelope used across all endpoints."""

    success: bool = True
    message: str = "OK"
    data: Optional[T] = None
    error: Optional[dict[str, Any]] = None


class HealthData(BaseModel):
    status: str
    app_name: str
    environment: str
    database: str
    llm_provider: str


class DemoRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=4000, description="Input text or prompt")
    mode: str = Field(
        default="echo",
        description="echo | llm | rag_check | soc_analysis | vuln_audit | phishing_check | ioc_extract | security_audit",
    )
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)


class DemoResponseData(BaseModel):
    mode: str
    input_prompt: str
    output: str
    provider: str
    metadata: dict[str, Any] = Field(default_factory=dict)
