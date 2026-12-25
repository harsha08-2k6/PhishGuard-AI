"""CRUD repository for Record and Project models."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.record import Project, Record
from app.schemas.record import ProjectCreate, RecordCreate, RecordUpdate


class RecordRepository:
    """Encapsulates database queries for Record entities."""

    def list_records(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Record]:
        query = db.query(Record)
        if category:
            query = query.filter(Record.category == category)
        if status:
            query = query.filter(Record.status == status)
        return query.order_by(Record.id.desc()).offset(skip).limit(limit).all()

    def get_by_id(self, db: Session, record_id: int) -> Optional[Record]:
        return db.query(Record).filter(Record.id == record_id).first()

    def create(self, db: Session, payload: RecordCreate) -> Record:
        record = Record(**payload.model_dump())
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def update(self, db: Session, record: Record, payload: RecordUpdate) -> Record:
        updates = payload.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(record, key, value)
        db.commit()
        db.refresh(record)
        return record

    def delete(self, db: Session, record: Record) -> None:
        db.delete(record)
        db.commit()


class ProjectRepository:
    """Encapsulates database queries for Project entities."""

    def get_or_create_default(self, db: Session) -> Project:
        project = db.query(Project).filter(Project.name == "Default Workspace").first()
        if project is None:
            project = Project(
                name="Default Workspace",
                description="Reusable starter workspace for hackathon prototyping.",
            )
            db.add(project)
            db.commit()
            db.refresh(project)
        return project

    def create(self, db: Session, payload: ProjectCreate) -> Project:
        project = Project(**payload.model_dump())
        db.add(project)
        db.commit()
        db.refresh(project)
        return project


record_repo = RecordRepository()
project_repo = ProjectRepository()
