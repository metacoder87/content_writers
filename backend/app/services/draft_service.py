from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser
from typing import Any

from markdown_it import MarkdownIt

from app.schemas.article import SourceItem


_markdown_renderer = MarkdownIt("commonmark", {"html": True, "linkify": True, "typographer": True})


class _HTMLStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def get_text(self) -> str:
        return " ".join(self._parts)


def normalize_markdown(markdown_text: str) -> str:
    text = (markdown_text or "").strip()
    fenced_match = re.fullmatch(r"```(?:markdown|md)?\s*(.*?)```", text, flags=re.DOTALL)
    if fenced_match:
        text = fenced_match.group(1).strip()

    text = text.replace("\r\n", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def markdown_to_html(markdown_text: str) -> str:
    return _markdown_renderer.render(normalize_markdown(markdown_text))


def html_to_text(html_text: str) -> str:
    stripper = _HTMLStripper()
    stripper.feed(html_text or "")
    text = stripper.get_text()
    text = unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def coerce_markdown(markdown_text: str | None, html_text: str) -> str:
    if markdown_text and markdown_text.strip():
        return normalize_markdown(markdown_text)
    return normalize_markdown(html_to_text(html_text))


def derive_title(markdown_text: str, fallback_topic: str) -> str:
    heading_match = re.search(r"^\s*#\s+(.+)$", markdown_text, flags=re.MULTILINE)
    if heading_match:
        return heading_match.group(1).strip()

    first_line = next((line.strip() for line in markdown_text.splitlines() if line.strip()), "")
    return first_line[:120] if first_line else fallback_topic


def dedupe_sources(source_items: list[SourceItem | dict[str, Any]]) -> list[SourceItem]:
    seen_urls: set[str] = set()
    deduped: list[SourceItem] = []

    for item in source_items:
        if isinstance(item, SourceItem):
            source = item
        else:
            source = SourceItem.model_validate(item)

        if not source.url or source.url in seen_urls:
            continue

        seen_urls.add(source.url)
        deduped.append(source)

    return deduped
