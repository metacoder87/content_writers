from __future__ import annotations

import importlib.util
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from uuid import uuid4

import httpx
from crewai import Crew, Process

from app.core.config import Settings, get_settings
from app.crew.agents import build_agents, create_llm
from app.crew.tasks import build_generation_tasks, build_regeneration_tasks
from app.crew.tools import DuckDuckGoSearchTool
from app.schemas.article import SourceItem
from app.schemas.generation import DraftResponse, GenerateArticleRequest, HealthResponse, RegenerateArticleRequest
from app.services.draft_service import dedupe_sources, derive_title, markdown_to_html, normalize_markdown
from app.services.topic_factory import TopicModuleConfig, get_topic_module


class CrewRunner:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.settings.ensure_directories()
        self._configure_runtime()

    def generate_article(self, payload: GenerateArticleRequest) -> DraftResponse:
        module = self._get_module(payload.topic_module)
        self._ensure_llm_ready()

        search_tool = self._build_search_tool()
        crew = self._build_crew(
            module=module,
            search_tool=search_tool,
            tasks_builder=lambda agents: build_generation_tasks(
                agents=agents,
                module=module,
                topic=payload.topic,
                guidance_prompt=payload.guidance_prompt,
            ),
        )
        result = crew.kickoff()

        markdown = normalize_markdown(result.raw)
        if not markdown:
            raise RuntimeError("The generator returned an empty article.")

        title = derive_title(markdown, payload.topic or module.label)
        return DraftResponse(
            draft_id=str(uuid4()),
            title=title,
            topic_module=module.key,
            topic=payload.topic or title,
            guidance_prompt=payload.guidance_prompt,
            content_markdown=markdown,
            content_html=markdown_to_html(markdown),
            sources=self._normalize_sources(search_tool.get_sources()),
            created_at=datetime.now(timezone.utc),
        )

    def regenerate_article(self, payload: RegenerateArticleRequest) -> DraftResponse:
        module = self._get_module(payload.topic_module)
        self._ensure_llm_ready()

        search_tool = self._build_search_tool()
        crew = self._build_crew(
            module=module,
            search_tool=search_tool,
            tasks_builder=lambda agents: build_regeneration_tasks(
                agents=agents,
                module=module,
                topic=payload.topic,
                current_draft=payload.current_draft,
                user_feedback=payload.user_feedback,
                guidance_prompt=payload.guidance_prompt,
            ),
        )
        result = crew.kickoff()

        markdown = normalize_markdown(result.raw)
        if not markdown:
            raise RuntimeError("The regenerator returned an empty article.")

        title = derive_title(markdown, payload.topic)
        return DraftResponse(
            draft_id=str(uuid4()),
            title=title,
            topic_module=module.key,
            topic=payload.topic,
            guidance_prompt=payload.guidance_prompt,
            content_markdown=markdown,
            content_html=markdown_to_html(markdown),
            sources=self._normalize_sources(search_tool.get_sources()),
            created_at=datetime.now(timezone.utc),
        )

    def health(self) -> HealthResponse:
        llm_ready, llm_message = self._check_llm_connection()
        search_ready = importlib.util.find_spec("duckduckgo_search") is not None

        return HealthResponse(
            status="ok" if llm_ready else "degraded",
            database="ok" if self.settings.sqlite_path.parent.exists() else "missing",
            llm=llm_message,
            model=self.settings.resolved_llm_model,
            search="ready" if search_ready else "missing duckduckgo-search dependency",
        )

    def _build_search_tool(self) -> DuckDuckGoSearchTool:
        return DuckDuckGoSearchTool(
            max_results=self.settings.search_results_limit,
            page_fetch_limit=self.settings.search_page_fetch_limit,
            request_timeout_seconds=self.settings.request_timeout_seconds,
        )

    def _build_crew(
        self,
        module: TopicModuleConfig,
        search_tool: DuckDuckGoSearchTool,
        tasks_builder: Callable,
    ) -> Crew:
        agents = build_agents(
            llm=create_llm(self.settings),
            module=module,
            search_tool=search_tool,
            verbose=self.settings.crewai_verbose,
        )
        tasks = tasks_builder(agents)

        return Crew(
            name=f"{module.key}_crew",
            agents=list(agents.values()),
            tasks=tasks,
            process=Process.sequential,
            cache=False,
            memory=False,
            verbose=self.settings.crewai_verbose,
            tracing=self.settings.crewai_tracing_enabled,
        )

    def _configure_runtime(self) -> None:
        storage_dir = Path(self.settings.crewai_storage_dir)
        storage_dir.mkdir(parents=True, exist_ok=True)

        os.environ["CREWAI_TRACING_ENABLED"] = "false"
        if self.settings.crewai_disable_telemetry:
            os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
            os.environ["OTEL_SDK_DISABLED"] = "true"

        try:
            from crewai.events.listeners.tracing.utils import set_suppress_tracing_messages

            set_suppress_tracing_messages(True)
        except Exception:
            pass

        self._patch_crewai_storage(storage_dir)

    def _patch_crewai_storage(self, storage_dir: Path) -> None:
        def storage_path() -> str:
            return str(storage_dir)

        import crewai.events.listeners.tracing.utils as tracing_utils
        import crewai.flow.persistence.sqlite as flow_sqlite
        import crewai.memory.storage.kickoff_task_outputs_storage as kickoff_storage
        import crewai.utilities.paths as crew_paths

        crew_paths.db_storage_path = storage_path
        kickoff_storage.db_storage_path = storage_path
        flow_sqlite.db_storage_path = storage_path
        tracing_utils.db_storage_path = storage_path

    def _ensure_llm_ready(self) -> None:
        llm_ready, llm_message = self._check_llm_connection()
        if not llm_ready:
            raise RuntimeError(llm_message)

    def _check_llm_connection(self) -> tuple[bool, str]:
        try:
            if self.settings.llm_provider == "ollama":
                response = httpx.get(
                    f"{self.settings.llm_base_url.rstrip('/')}/api/tags",
                    timeout=self.settings.request_timeout_seconds,
                )
                response.raise_for_status()
                payload = response.json()
                available_models = {item["name"] for item in payload.get("models", [])}
            else:
                response = httpx.get(
                    f"{self.settings.llm_base_url.rstrip('/')}/v1/models",
                    timeout=self.settings.request_timeout_seconds,
                )
                response.raise_for_status()
                payload = response.json()
                available_models = {item["id"] for item in payload.get("data", [])}
        except Exception as exc:
            return False, f"Could not reach local LLM endpoint: {exc}"

        expected_model = self.settings.llm_model.split("/", maxsplit=1)[-1]
        if expected_model not in available_models:
            available_list = ", ".join(sorted(available_models)) or "none"
            return False, f"Configured model '{expected_model}' was not found. Available models: {available_list}"

        return True, "ready"

    @staticmethod
    def _normalize_sources(source_items: list[dict[str, str]]) -> list[SourceItem]:
        return dedupe_sources(source_items)

    @staticmethod
    def _get_module(module_key: str) -> TopicModuleConfig:
        try:
            return get_topic_module(module_key)
        except KeyError as exc:
            raise ValueError(str(exc)) from exc
