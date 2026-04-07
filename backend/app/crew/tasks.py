from __future__ import annotations

from datetime import datetime

from crewai import Agent, Task

from app.services.topic_factory import TopicModuleConfig


def _user_guidance_text(guidance_prompt: str | None) -> str:
    return guidance_prompt or "No extra user guidance was provided."


def _user_topic_text(topic: str | None) -> str:
    return topic or "No specific topic was supplied. Choose the best topic for this module."


def build_generation_tasks(
    agents: dict[str, Agent],
    module: TopicModuleConfig,
    topic: str | None,
    guidance_prompt: str | None,
) -> list[Task]:
    today = datetime.now().strftime("%B %d, %Y")

    ideation_task = Task(
        description=(
            f"Today is {today}.\n"
            f"You are creating an article in the '{module.label}' module.\n"
            f"Module description: {module.description}\n"
            f"Audience: {module.audience}\n"
            f"Style guide: {module.style_guide}\n"
            f"Search focus: {module.search_focus}\n\n"
            f"User topic input: {_user_topic_text(topic)}\n"
            f"User guidance: {_user_guidance_text(guidance_prompt)}\n\n"
            "Choose one focused article angle for this run.\n"
            "If the user supplied a topic, refine it instead of replacing it.\n"
            "Return:\n"
            "- A working title\n"
            "- The final article topic in one sentence\n"
            "- 3 to 5 reasons the angle matters now\n"
            "- 3 web-search queries for the researcher"
        ),
        expected_output="A concise article brief with a working title, angle, reasons, and search queries.",
        agent=agents["strategist"],
        markdown=True,
    )

    research_task = Task(
        description=(
            "Use the strategist brief to research the article.\n"
            "You must use the DuckDuckGo search tool to gather current information.\n"
            "Prefer original documentation, primary announcements, reputable analysis, or other high-signal sources.\n"
            "Capture the most useful facts, tensions, examples, and practical takeaways.\n"
            "If sources disagree, note the disagreement instead of guessing.\n"
            "End with a 'Sources' section listing the most useful URLs with one-line notes."
        ),
        expected_output="A research dossier with evidence-backed bullet points and a Sources section.",
        agent=agents["researcher"],
        context=[ideation_task],
        markdown=True,
    )

    writing_task = Task(
        description=(
            f"Write a clean, publication-ready article in Markdown for {module.audience}.\n"
            "Requirements:\n"
            "- Start with a single H1 title\n"
            "- Use strong H2 and H3 subheadings where useful\n"
            "- Keep paragraphs readable and specific\n"
            "- Add examples or concrete scenarios when they improve clarity\n"
            "- Do not mention agents, prompts, tasks, or the research process\n"
            "- Do not add fake citations or URLs inside the article body\n"
            "- Avoid generic AI filler and bloated transitions\n"
            "- Aim for roughly 900 to 1400 words unless the topic clearly calls for less"
        ),
        expected_output="A complete first draft of the article in pure Markdown.",
        agent=agents["writer"],
        context=[ideation_task, research_task],
        markdown=True,
    )

    editing_task = Task(
        description=(
            "Perform a final editorial pass on the article.\n"
            "Tighten the structure, remove repetition, fix awkward phrasing, and preserve factual accuracy.\n"
            "Keep the article natural and human-sounding.\n"
            "Return only the final article in pure Markdown with a single H1 title."
        ),
        expected_output="The final, polished article in pure Markdown.",
        agent=agents["editor"],
        context=[writing_task, research_task],
        markdown=True,
    )

    return [ideation_task, research_task, writing_task, editing_task]


def build_regeneration_tasks(
    agents: dict[str, Agent],
    module: TopicModuleConfig,
    topic: str,
    current_draft: str,
    user_feedback: str | None,
    guidance_prompt: str | None,
) -> list[Task]:
    today = datetime.now().strftime("%B %d, %Y")

    revision_research_task = Task(
        description=(
            f"Today is {today}.\n"
            f"Article module: {module.label}\n"
            f"Topic: {topic}\n"
            f"Guidance prompt: {_user_guidance_text(guidance_prompt)}\n"
            f"User feedback on the current draft: {_user_guidance_text(user_feedback)}\n\n"
            "Current draft:\n"
            f"{current_draft}\n\n"
            "Assess what should change. Use the DuckDuckGo search tool if you need fresher facts, better examples, or stronger validation.\n"
            "Return:\n"
            "- The key weaknesses in the current draft\n"
            "- The revision plan\n"
            "- Any new facts, examples, or source-backed insights\n"
            "- A Sources section if search was used"
        ),
        expected_output="A revision brief that explains what to change and includes any fresh source-backed insights.",
        agent=agents["researcher"],
        markdown=True,
    )

    rewrite_task = Task(
        description=(
            "Rewrite the article using the current draft and revision brief.\n"
            "Preserve the strongest material, but apply the feedback decisively.\n"
            "Return a complete revised article in pure Markdown."
        ),
        expected_output="A full revised article draft in pure Markdown.",
        agent=agents["writer"],
        context=[revision_research_task],
        markdown=True,
    )

    editing_task = Task(
        description=(
            "Do the final editorial pass on the revised article.\n"
            "Make it cleaner, tighter, and more readable without flattening its voice.\n"
            "Return only the final article in pure Markdown with a single H1 title."
        ),
        expected_output="The final regenerated article in pure Markdown.",
        agent=agents["editor"],
        context=[rewrite_task, revision_research_task],
        markdown=True,
    )

    return [revision_research_task, rewrite_task, editing_task]
