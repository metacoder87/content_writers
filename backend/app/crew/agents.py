from __future__ import annotations

from crewai import Agent, LLM

from app.core.config import Settings
from app.crew.tools import DuckDuckGoSearchTool
from app.services.topic_factory import TopicModuleConfig


def create_llm(settings: Settings) -> LLM:
    llm_kwargs: dict[str, object] = {
        "base_url": settings.llm_base_url,
        "temperature": settings.llm_temperature,
    }
    if settings.llm_api_key:
        llm_kwargs["api_key"] = settings.llm_api_key

    return LLM(model=settings.resolved_llm_model, **llm_kwargs)


def build_agents(
    llm: LLM,
    module: TopicModuleConfig,
    search_tool: DuckDuckGoSearchTool,
    verbose: bool = False,
) -> dict[str, Agent]:
    shared_context = (
        f"Module: {module.label}. "
        f"Audience: {module.audience}. "
        f"Style guide: {module.style_guide}. "
        f"Research focus: {module.search_focus}."
    )

    strategist = Agent(
        role=module.strategist.role,
        goal=f"{module.strategist.goal} {shared_context}",
        backstory=module.strategist.backstory,
        llm=llm,
        verbose=verbose,
        max_iter=8,
        inject_date=True,
    )

    researcher = Agent(
        role=module.researcher.role,
        goal=f"{module.researcher.goal} {shared_context}",
        backstory=module.researcher.backstory,
        llm=llm,
        tools=[search_tool],
        verbose=verbose,
        max_iter=10,
        inject_date=True,
    )

    writer = Agent(
        role=module.writer.role,
        goal=f"{module.writer.goal} {shared_context}",
        backstory=module.writer.backstory,
        llm=llm,
        verbose=verbose,
        max_iter=10,
        inject_date=True,
    )

    editor = Agent(
        role=module.editor.role,
        goal=f"{module.editor.goal} {shared_context}",
        backstory=module.editor.backstory,
        llm=llm,
        verbose=verbose,
        max_iter=8,
        inject_date=True,
    )

    return {
        "strategist": strategist,
        "researcher": researcher,
        "writer": writer,
        "editor": editor,
    }
