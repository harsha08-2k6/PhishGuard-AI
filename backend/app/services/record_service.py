"""Service layer for Record operations."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.record import Record
from app.repositories.record_repository import record_repo
from app.schemas.record import RecordCreate, RecordUpdate


class RecordService:
    """Business logic wrapper around RecordRepository."""

    def list_records(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Record]:
        return record_repo.list_records(db, skip=skip, limit=limit, category=category, status=status)

    def get_record(self, db: Session, record_id: int) -> Record:
        record = record_repo.get_by_id(db, record_id)
        if record is None:
            raise NotFoundError("Record", record_id)
        return record

    def create_record(self, db: Session, payload: RecordCreate) -> Record:
        return record_repo.create(db, payload)

    def update_record(self, db: Session, record_id: int, payload: RecordUpdate) -> Record:
        record = self.get_record(db, record_id)
        return record_repo.update(db, record, payload)

    def delete_record(self, db: Session, record_id: int) -> None:
        record = self.get_record(db, record_id)
        record_repo.delete(db, record)


record_service = RecordService()
