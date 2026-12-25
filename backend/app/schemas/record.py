"""Pydantic schemas for generic Record and Project CRUD operations."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str = Field(default="")


class ProjectCreate(ProjectBase):
    pass


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class RecordBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="general", max_length=100)
    status: str = Field(default="active", max_length=50)
    content: str = Field(default="")
    metadata_json: str = Field(default="{}")
    project_id: Optional[int] = None


class RecordCreate(RecordBase):
    pass


class RecordUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    category: Optional[str] = Field(default=None, max_length=100)
    status: Optional[str] = Field(default=None, max_length=50)
    content: Optional[str] = None
    metadata_json: Optional[str] = None
    project_id: Optional[int] = None


class RecordOut(RecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
