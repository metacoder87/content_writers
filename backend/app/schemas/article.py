from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SourceItem(BaseModel):
    title: str
    url: str
    snippet: str | None = None
    content_preview: str | None = None


class SaveArticleRequest(BaseModel):
    title: str
    topic_module: str
    topic: str
    guidance_prompt: str | None = None
    content_markdown: str | None = None
    content_html: str
    sources: list[SourceItem] = Field(default_factory=list)

    @field_validator("title", "topic_module", "topic", "content_html", mode="before")
    @classmethod
    def trim_required_strings(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("guidance_prompt", "content_markdown", mode="before")
    @classmethod
    def trim_optional_strings(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class ArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    topic_module: str
    topic: str
    guidance_prompt: str | None = None
    content_markdown: str
    content_html: str
    sources: list[SourceItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
