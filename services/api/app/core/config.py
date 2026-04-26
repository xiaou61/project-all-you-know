from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Code Intelligence Platform"
    environment: str = "development"
    database_url: str = Field(
        default="postgresql+asyncpg://codeintel:codeintel@localhost:5432/codeintel"
    )
    redis_url: str = "redis://localhost:6379/0"
    analysis_execution_mode: str = "celery"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None
    openai_model: str = "gpt-5.5"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_timeout_seconds: float = 45.0
    ai_credential_secret: Optional[str] = None
    use_pgvector: bool = False
    repository_workspace: Path = Path("workspace/repos")
    max_repo_files: int = 5000
    max_file_bytes: int = 512 * 1024
    max_chat_context_items: int = 8

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.repository_workspace.mkdir(parents=True, exist_ok=True)
    return settings
