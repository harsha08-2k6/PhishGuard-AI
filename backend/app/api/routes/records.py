"""Generic CRUD endpoints for Record resources."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.common import ApiResponse
from app.schemas.record import RecordCreate, RecordOut, RecordUpdate
from app.services.record_service import record_service

router = APIRouter(prefix="/v1/records", tags=["Records"])


@router.get("", response_model=ApiResponse[List[RecordOut]])
def list_records(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> ApiResponse[List[RecordOut]]:
    """List records with optional filtering and pagination."""
    records = record_service.list_records(db, skip=skip, limit=limit, category=category, status=status)
    return ApiResponse(
        success=True,
        message=f"Retrieved {len(records)} record(s).",
        data=[RecordOut.model_validate(r) for r in records],
    )


@router.post("", response_model=ApiResponse[RecordOut], status_code=201)
def create_record(
    payload: RecordCreate,
    db: Session = Depends(get_db),
) -> ApiResponse[RecordOut]:
    """Create a new generic record."""
    record = record_service.create_record(db, payload)
    return ApiResponse(
        success=True,
        message="Record created successfully.",
        data=RecordOut.model_validate(record),
    )


@router.put("/{record_id}", response_model=ApiResponse[RecordOut])
def update_record(
    record_id: int,
    payload: RecordUpdate,
    db: Session = Depends(get_db),
) -> ApiResponse[RecordOut]:
    """Update an existing record by ID."""
    record = record_service.update_record(db, record_id, payload)
    return ApiResponse(
        success=True,
        message="Record updated successfully.",
        data=RecordOut.model_validate(record),
    )


@router.delete("/{record_id}", response_model=ApiResponse[dict])
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
) -> ApiResponse[dict]:
    """Delete a record by ID."""
    record_service.delete_record(db, record_id)
    return ApiResponse(
        success=True,
        message=f"Record {record_id} deleted successfully.",
        data={"deleted_id": record_id},
    )
