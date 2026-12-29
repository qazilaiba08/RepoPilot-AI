"""Optional MongoDB Atlas persistence; session memory remains in Streamlit."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class MemoryStore:
    def __init__(self, mongo_uri: str | None = None, database: str = "repopilot") -> None:
        self.collection = None
        self.error = None
        if not mongo_uri:
            return
        try:
            from pymongo import MongoClient
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=3500)
            client.admin.command("ping")
            self.collection = client[database]["repository_history"]
        except Exception as exc:
            self.error = str(exc)
            self.collection = None

    @property
    def enabled(self) -> bool:
        return self.collection is not None

    def save_analysis(self, repo_url: str, repo_name: str, preference: str = "") -> None:
        if not self.enabled:
            return
        try:
            self.collection.insert_one({
                "repo_url": repo_url,
                "repo_name": repo_name,
                "preference": preference[:500],
                "created_at": datetime.now(timezone.utc),
            })
        except Exception as exc:
            self.error = str(exc)

    def recent_repositories(self, limit: int = 8) -> list[dict[str, Any]]:
        if not self.enabled:
            return []
        try:
            cursor = self.collection.find(
                {}, {"_id": 0, "repo_url": 1, "repo_name": 1, "created_at": 1}
            ).sort("created_at", -1).limit(limit)
            return list(cursor)
        except Exception as exc:
            self.error = str(exc)
            return []
