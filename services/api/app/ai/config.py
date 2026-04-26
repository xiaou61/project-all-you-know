from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.crypto import decrypt_secret
from app.models import UserAiSetting


@dataclass(frozen=True)
class AIProviderConfig:
    api_key: str
    base_url: Optional[str]
    model: str
    embedding_model: str
    source: str

    def to_state(self) -> dict[str, Any]:
        return asdict(self)


def ai_config_from_state(state: dict[str, Any]) -> Optional[AIProviderConfig]:
    raw = state.get("ai_config")
    if isinstance(raw, AIProviderConfig):
        return raw
    if not isinstance(raw, dict):
        return environment_ai_config()
    api_key = raw.get("api_key")
    if not api_key:
        return environment_ai_config()
    return AIProviderConfig(
        api_key=api_key,
        base_url=_clean_optional(raw.get("base_url")),
        model=raw.get("model") or get_settings().openai_model,
        embedding_model=raw.get("embedding_model") or get_settings().openai_embedding_model,
        source=raw.get("source") or "state",
    )


async def resolve_ai_config(
    session: AsyncSession,
    user_id: Optional[str],
) -> Optional[AIProviderConfig]:
    if user_id:
        result = await session.execute(select(UserAiSetting).where(UserAiSetting.user_id == user_id))
        user_setting = result.scalar_one_or_none()
        if user_setting:
            api_key = decrypt_secret(user_setting.encrypted_api_key)
            if api_key:
                return AIProviderConfig(
                    api_key=api_key,
                    base_url=_clean_optional(user_setting.base_url),
                    model=user_setting.model,
                    embedding_model=user_setting.embedding_model,
                    source="user",
                )
    return environment_ai_config()


def environment_ai_config() -> Optional[AIProviderConfig]:
    settings = get_settings()
    if not settings.openai_api_key:
        return None
    return AIProviderConfig(
        api_key=settings.openai_api_key,
        base_url=_clean_optional(settings.openai_base_url),
        model=settings.openai_model,
        embedding_model=settings.openai_embedding_model,
        source="environment",
    )


def openai_client(config: AIProviderConfig):
    from openai import OpenAI

    settings = get_settings()
    kwargs: dict[str, Any] = {
        "api_key": config.api_key,
        "max_retries": 0,
        "timeout": settings.openai_timeout_seconds,
    }
    if config.base_url:
        kwargs["base_url"] = config.base_url
    return OpenAI(**kwargs)


def sanitize_ai_error(exc: Exception) -> str:
    name = exc.__class__.__name__
    return f"连接失败：{name}"


def _clean_optional(value: Any) -> Optional[str]:
    if value is None:
        return None
    stripped = str(value).strip()
    return stripped or None
