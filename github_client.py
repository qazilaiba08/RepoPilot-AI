"""Unauthenticated GitHub REST API client for public repositories."""
from __future__ import annotations

import base64
import re
from typing import Any
from urllib.parse import urlparse

import requests


class GitHubAPIError(RuntimeError):
    """Raised when GitHub returns an unusable response."""


class GitHubClient:
    API_ROOT = "https://api.github.com"

    def __init__(self, timeout: int = 20) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoPilot-AI",
        })

    @staticmethod
    def parse_repo_url(repo_url: str) -> tuple[str, str]:
        value = repo_url.strip()
        if not value:
            raise ValueError("Enter a GitHub repository URL.")
        if "://" not in value:
            value = "https://" + value
        parsed = urlparse(value)
        if parsed.hostname not in {"github.com", "www.github.com"}:
            raise ValueError("Please enter a URL from github.com.")
        parts = [part for part in parsed.path.strip("/").split("/") if part]
        if len(parts) < 2:
            raise ValueError("Use a repository URL such as https://github.com/owner/repo.")
        owner, repo = parts[0], re.sub(r"\.git$", "", parts[1])
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
            raise ValueError("The repository URL contains invalid owner or repository characters.")
        return owner, repo

    def _get(self, endpoint: str) -> Any:
        url = f"{self.API_ROOT}{endpoint}"
        try:
            response = self.session.get(url, timeout=self.timeout)
        except requests.RequestException as exc:
            raise GitHubAPIError(f"Could not reach GitHub: {exc}") from exc
        if response.status_code == 404:
            raise GitHubAPIError("Repository or README not found. Check that the repository is public.")
        if response.status_code == 403:
            remaining = response.headers.get("X-RateLimit-Remaining", "unknown")
            raise GitHubAPIError(
                f"GitHub API rate limit or access restriction (remaining: {remaining}). Try again later."
            )
        if not response.ok:
            raise GitHubAPIError(f"GitHub API returned HTTP {response.status_code}: {response.text[:250]}")
        try:
            return response.json()
        except ValueError as exc:
            raise GitHubAPIError("GitHub returned an invalid JSON response.") from exc

    def repository_info(self, repo_url: str) -> dict[str, Any]:
        owner, repo = self.parse_repo_url(repo_url)
        data = self._get(f"/repos/{owner}/{repo}")
        return {
            "name": data.get("full_name", f"{owner}/{repo}"),
            "description": data.get("description") or "No description provided.",
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "open_issues": data.get("open_issues_count", 0),
            "owner": (data.get("owner") or {}).get("login", owner),
            "url": data.get("html_url", repo_url),
            "default_branch": data.get("default_branch", "main"),
            "license": ((data.get("license") or {}).get("spdx_id") or "Not specified"),
            "updated_at": data.get("updated_at", "Unknown"),
        }

    def languages(self, repo_url: str) -> dict[str, int]:
        owner, repo = self.parse_repo_url(repo_url)
        data = self._get(f"/repos/{owner}/{repo}/languages")
        return {str(name): int(byte_count) for name, byte_count in data.items()}

    def readme(self, repo_url: str) -> dict[str, str]:
        owner, repo = self.parse_repo_url(repo_url)
        data = self._get(f"/repos/{owner}/{repo}/readme")
        encoded = data.get("content", "")
        try:
            content = base64.b64decode(encoded).decode("utf-8", errors="replace")
        except (ValueError, TypeError) as exc:
            raise GitHubAPIError("Could not decode the repository README.") from exc
        return {
            "name": data.get("name", "README"),
            "path": data.get("path", "README.md"),
            "html_url": data.get("html_url", ""),
            "content": content,
        }
