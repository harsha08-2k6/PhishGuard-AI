"""Generic demonstration endpoints for frontend-backend-AI verification."""

from fastapi import APIRouter, Depends

from app.core.config import Settings
from app.dependencies import get_settings
from app.schemas.common import ApiResponse, DemoRequest, DemoResponseData
from app.services.demo_service import demo_service

router = APIRouter(prefix="/v1/demo", tags=["Demo"])


@router.get("", response_model=ApiResponse[dict])
def get_demo_info(settings: Settings = Depends(get_settings)) -> ApiResponse[dict]:
    """Return basic backend configuration info for connection testing."""
    return ApiResponse(
        success=True,
        message="Backend demo endpoint is reachable.",
        data={
            "app_name": settings.APP_NAME,
            "environment": settings.APP_ENV,
            "llm_provider": settings.LLM_PROVIDER,
            "database_type": "sqlite" if settings.is_sqlite else "postgresql",
            "supported_modes": ["echo", "llm", "rag_check"],
        },
    )


@router.post("", response_model=ApiResponse[DemoResponseData])
def run_demo(
    payload: DemoRequest,
    settings: Settings = Depends(get_settings),
) -> ApiResponse[DemoResponseData]:
    """Run a generic echo, LLM, or RAG status check."""
    result = demo_service.run_demo(
        prompt=payload.prompt,
        mode=payload.mode,
        settings=settings,
        temperature=payload.temperature,
    )
    return ApiResponse(success=True, message="Demo executed successfully.", data=result)
