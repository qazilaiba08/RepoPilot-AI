"""CrewAI RepositoryAnalystAgent and resilient Gemini execution."""
from __future__ import annotations

import os
import re
import time
from typing import Any

from crewai import Agent, Crew, LLM, Process, Task

from tools import RepositoryInfoTool, LanguageAnalyzerTool, ReadmeReaderTool


def _is_transient_provider_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(token in message for token in (
        "503", "429", "resource_exhausted", "service unavailable",
        "rate limit", "quota", "overloaded", "temporarily unavailable",
    ))


def run_repository_analysis(
    repo_url: str,
    question: str,
    api_key: str,
    models: list[str] | None = None,
    activity_callback=None,
) -> str:
    """Run one Crew with three real GitHub tools; retry transient Gemini failures."""
    if not api_key or not api_key.strip():
        raise ValueError("Enter a Gemini API key in the sidebar.")
    model_candidates = models or ["gemini-3.6-flash", "gemini-3.1-flash"]
    toolset = [RepositoryInfoTool(), LanguageAnalyzerTool(), ReadmeReaderTool()]

    from tools import set_activity_logger
    set_activity_logger(activity_callback)

    last_error: Exception | None = None
    for model in model_candidates:
        for attempt in range(3):
            try:
                llm = LLM(
                    model=f"gemini/{model.strip()}",
                    api_key=api_key.strip(),
                    temperature=0.2,
                    timeout=90,
                    max_tokens=3500,
                )
                analyst = Agent(
                    role="Repository Analyst",
                    goal=(
                        "Accurately analyze public GitHub repositories using the supplied "
                        "GitHub tools and explain technical details clearly."
                    ),
                    backstory=(
                        "You are RepositoryAnalystAgent, a careful senior software engineer. "
                        "Use the repository_info, language_analyzer and readme_reader tools "
                        "to ground repository claims. Never invent files, architecture, "
                        "metrics or implementation details. State when evidence is missing."
                    ),
                    tools=toolset,
                    llm=llm,
                    verbose=False,
                    allow_delegation=False,
                    max_iter=7,
                )
                task = Task(
                    description=(
                        f"Analyze this public GitHub repository: {repo_url}\n\n"
                        f"User request: {question}\n\n"
                        "Call all three tools at least once. Synthesize the metadata, language "
                        "usage and README. For follow-up questions, distinguish facts returned "
                        "by GitHub/README from reasonable technical interpretation. Give a "
                        "clear, structured answer and cite the source type (GitHub API or README)."
                    ),
                    expected_output=(
                        "A technically accurate Markdown answer with concise headings, "
                        "evidence-based findings, and explicit limitations."
                    ),
                    agent=analyst,
                )
                crew = Crew(
                    agents=[analyst],
                    tasks=[task],
                    process=Process.sequential,
                    verbose=False,
                )
                result = crew.kickoff()
                return str(getattr(result, "raw", result))
            except Exception as exc:
                last_error = exc
                if not _is_transient_provider_error(exc):
                    raise RuntimeError(f"Gemini/CrewAI request failed: {exc}") from exc
                if attempt < 2:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                break
    raise RuntimeError(
        "Gemini is temporarily unavailable or rate-limited across the configured models. "
        f"Last error: {last_error}"
    )
