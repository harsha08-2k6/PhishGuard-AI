"""Health check endpoint."""

from fastapi import APIRouter, Depends

from app.core.config import Settings
from app.database.session import check_db_connection
from app.dependencies import get_settings
from app.schemas.common import ApiResponse, HealthData

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=ApiResponse[HealthData])
def health_check(settings: Settings = Depends(get_settings)) -> ApiResponse[HealthData]:
    """Verify API availability and database connectivity."""
    db_ok = check_db_connection()
    data = HealthData(
        status="healthy" if db_ok else "degraded",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        database="connected" if db_ok else "disconnected",
        llm_provider=settings.LLM_PROVIDER,
    )
    return ApiResponse(success=db_ok, message="Health check completed.", data=data)
