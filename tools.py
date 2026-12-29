"""Three CrewAI tools backed by real public GitHub REST API calls."""
from __future__ import annotations

from typing import Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool

from github_client import GitHubClient

_activity_logger = None


def set_activity_logger(callback) -> None:
    """Register a UI callback for real tool execution events."""
    global _activity_logger
    _activity_logger = callback


def _log(name: str, repo_url: str, status: str) -> None:
    if _activity_logger:
        _activity_logger({"tool": name, "repository": repo_url, "status": status})


class RepoInput(BaseModel):
    repo_url: str = Field(..., description="Full public GitHub repository URL")


class RepositoryInfoTool(BaseTool):
    name: str = "repository_info"
    description: str = "Fetch repository name, description, stars, forks, open issues and owner from GitHub."
    args_schema: Type[BaseModel] = RepoInput

    def _run(self, repo_url: str) -> str:
        _log(self.name, repo_url, "started")
        try:
            result = GitHubClient().repository_info(repo_url)
            _log(self.name, repo_url, "completed")
            return str(result)
        except Exception as exc:
            _log(self.name, repo_url, f"failed: {exc}")
            raise


class LanguageAnalyzerTool(BaseTool):
    name: str = "language_analyzer"
    description: str = "Retrieve programming languages and byte usage for a public GitHub repository."
    args_schema: Type[BaseModel] = RepoInput

    def _run(self, repo_url: str) -> str:
        _log(self.name, repo_url, "started")
        try:
            languages = GitHubClient().languages(repo_url)
            total = sum(languages.values())
            result = {
                "bytes_by_language": languages,
                "percent_by_language": {
                    key: round(value / total * 100, 2) if total else 0
                    for key, value in languages.items()
                },
            }
            _log(self.name, repo_url, "completed")
            return str(result)
        except Exception as exc:
            _log(self.name, repo_url, f"failed: {exc}")
            raise


class ReadmeReaderTool(BaseTool):
    name: str = "readme_reader"
    description: str = "Fetch and decode the repository README documentation from GitHub."
    args_schema: Type[BaseModel] = RepoInput

    def _run(self, repo_url: str) -> str:
        _log(self.name, repo_url, "started")
        try:
            result = GitHubClient().readme(repo_url)
            # Keep tool output bounded; the UI separately displays the full README.
            result["content"] = result["content"][:14000]
            _log(self.name, repo_url, "completed")
            return str(result)
        except Exception as exc:
            _log(self.name, repo_url, f"failed: {exc}")
            raise
