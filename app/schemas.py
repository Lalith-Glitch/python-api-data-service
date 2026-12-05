"""Pydantic schemas for upstream validation and API responses."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExternalPost(BaseModel):
    """Validated shape of a post received from JSONPlaceholder."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: int = Field(ge=1)
    user_id: int = Field(alias="userId", ge=1)
    title: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1)


class PostResponse(BaseModel):
    """Public representation of a post stored in our database."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    body: str
    summary: str
    word_count: int
    source: str
    fetched_at: datetime


class SyncResponse(BaseModel):
    fetched: int
    created: int
    updated: int
    message: str


class HealthResponse(BaseModel):
    status: str
    database: str
