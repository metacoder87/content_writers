from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.article import SourceItem


class GenerateArticleRequest(BaseModel):
    topic_module: str
    topic: str | None = None
    guidance_prompt: str | None = None

    @field_validator("topic_module", mode="before")
    @classmethod
    def trim_module(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("topic", "guidance_prompt", mode="before")
    @classmethod
    def trim_optional_strings(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class RegenerateArticleRequest(BaseModel):
    topic_module: str
    topic: str
    current_draft: str
    user_feedback: str | None = None
    guidance_prompt: str | None = None

    @field_validator("topic_module", "topic", "current_draft", mode="before")
    @classmethod
    def trim_required_strings(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("user_feedback", "guidance_prompt", mode="before")
    @classmethod
    def trim_optional_strings(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class DraftResponse(BaseModel):
    draft_id: str
    title: str
    topic_module: str
    topic: str
    guidance_prompt: str | None = None
    content_markdown: str
    content_html: str
    sources: list[SourceItem] = Field(default_factory=list)
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    database: str
    llm: str
    model: str
    search: str
