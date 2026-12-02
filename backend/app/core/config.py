"""Application configuration loaded from environment variables.

No secrets are hardcoded. All optional integrations (Claude API) are disabled
unless their environment variables are present; the deterministic local mode
is the default and requires no external services.
"""
from __future__ import annotations

import os
from functools import lru_cache


class Settings:
    APP_NAME: str = "TraceForge"
    APP_VERSION: str = "0.1.0"

    # Database. Default: local SQLite file so the app runs without services.
    # Docker Compose overrides with PostgreSQL via DATABASE_URL.
    DATABASE_URL: str = os.environ.get(
        "DATABASE_URL", "sqlite:///./traceforge.db"
    )

    # Optional Claude API adapter (LLM-assisted extraction).
    CLAUDE_API_KEY: str = os.environ.get("CLAUDE_API_KEY", "")
    CLAUDE_MODEL: str = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-5")

    # Upload restrictions
    MAX_UPLOAD_BYTES: int = 1_000_000  # 1 MB per file
    ALLOWED_UPLOAD_EXTENSIONS: tuple = (".py", ".sql", ".cfg", ".ini", ".txt", ".json")

    # Isolated workspace where generated change artifacts are written.
    GENERATED_ROOT: str = os.environ.get(
        "GENERATED_ROOT", os.path.join(os.path.dirname(__file__), "..", "..", "generated_changes")
    )

    @property
    def llm_enabled(self) -> bool:
        return bool(self.CLAUDE_API_KEY)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
