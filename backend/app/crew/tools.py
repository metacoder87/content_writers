from __future__ import annotations

import json
import re
from html import unescape

import httpx
from pydantic import BaseModel, Field, PrivateAttr

from crewai.tools import BaseTool


class DuckDuckGoSearchToolInput(BaseModel):
    query: str = Field(..., description="Search query for current web results.")
    max_results: int = Field(default=5, ge=1, le=10, description="Maximum number of search results to return.")


class DuckDuckGoSearchTool(BaseTool):
    name: str = "duckduckgo_search"
    description: str = (
        "Search the public web for current information and return the strongest results. "
        "Use this for recent facts, external validation, and source discovery."
    )
    args_schema: type[BaseModel] = DuckDuckGoSearchToolInput
    max_results: int = 5
    page_fetch_limit: int = 3
    request_timeout_seconds: int = 15
    _captured_sources: list[dict[str, str]] = PrivateAttr(default_factory=list)

    def _run(self, query: str, max_results: int = 5) -> str:
        try:
            from duckduckgo_search import DDGS
        except ImportError as exc:
            raise RuntimeError(
                "duckduckgo-search is not installed. Install backend dependencies before using web research."
            ) from exc

        safe_limit = max(1, min(max_results, self.max_results))

        try:
            with DDGS() as client:
                raw_results = list(client.text(query, max_results=safe_limit))
        except Exception as exc:  # pragma: no cover - runtime/network dependent
            return json.dumps(
                {"query": query, "results": [], "error": f"DuckDuckGo search failed: {exc}"},
                ensure_ascii=False,
            )

        normalized_results: list[dict[str, str | None]] = []
        for index, item in enumerate(raw_results):
            title = (item.get("title") or item.get("heading") or "Untitled result").strip()
            url = (item.get("href") or item.get("url") or "").strip()
            snippet = (item.get("body") or item.get("snippet") or "").strip()
            content_preview = self._fetch_page_excerpt(url) if index < self.page_fetch_limit and url else None

            normalized = {
                "title": title,
                "url": url,
                "snippet": snippet,
                "content_preview": content_preview,
            }
            normalized_results.append(normalized)

            if url:
                self._captured_sources.append(normalized)

        return json.dumps({"query": query, "results": normalized_results}, ensure_ascii=False)

    def get_sources(self) -> list[dict[str, str]]:
        deduped: list[dict[str, str]] = []
        seen_urls: set[str] = set()

        for item in self._captured_sources:
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue

            seen_urls.add(url)
            deduped.append(item)

        return deduped

    def _fetch_page_excerpt(self, url: str) -> str | None:
        try:
            response = httpx.get(
                url,
                timeout=self.request_timeout_seconds,
                follow_redirects=True,
                headers={"User-Agent": "LocalArticleStudio/1.0"},
            )
            response.raise_for_status()
        except Exception:
            return None

        content_type = response.headers.get("content-type", "")
        if "html" not in content_type:
            return None

        return self._html_to_excerpt(response.text)

    @staticmethod
    def _html_to_excerpt(html_text: str) -> str | None:
        cleaned = re.sub(r"(?is)<(script|style).*?>.*?</\\1>", " ", html_text)
        cleaned = re.sub(r"(?s)<[^>]+>", " ", cleaned)
        cleaned = unescape(cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned:
            return None
        return cleaned[:500]
