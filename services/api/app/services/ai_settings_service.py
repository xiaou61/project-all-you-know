from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.ai.config import AIProviderConfig, openai_client, sanitize_ai_error
from app.core.crypto import decrypt_secret, encrypt_secret, mask_secret
from app.models import User, UserAiSetting
from app.schemas import (
    AiSettingsRead,
    AiSettingsTestRequest,
    AiSettingsTestResponse,
    AiSettingsUpsertRequest,
)


async def read_ai_settings(session: AsyncSession, user: User) -> AiSettingsRead:
    setting = await _get_setting(session, user.id)
    if setting is None:
        return AiSettingsRead(
            provider="openai",
            base_url=None,
            model="gpt-5.5",
            embedding_model="text-embedding-3-small",
            api_key_configured=False,
            api_key_hint=None,
            is_valid=False,
            last_tested_at=None,
            last_error=None,
        )
    return _to_read(setting)


async def upsert_ai_settings(
    session: AsyncSession,
    user: User,
    payload: AiSettingsUpsertRequest,
) -> AiSettingsRead:
    setting = await _get_setting(session, user.id)
    if setting is None:
        setting = UserAiSetting(user_id=user.id, provider="openai")
        session.add(setting)

    setting.base_url = _clean_optional(payload.base_url)
    setting.model = payload.model.strip()
    setting.embedding_model = payload.embedding_model.strip()
    setting.last_error = None

    if payload.api_key is not None and payload.api_key.strip():
        api_key = payload.api_key.strip()
        setting.encrypted_api_key = encrypt_secret(api_key)
        setting.api_key_hint = mask_secret(api_key)
        setting.is_valid = False

    await session.commit()
    await session.refresh(setting)
    return _to_read(setting)


async def test_ai_settings(
    session: AsyncSession,
    user: User,
    payload: AiSettingsTestRequest,
) -> AiSettingsTestResponse:
    base_url = _clean_optional(payload.base_url)
    saved_setting = await _get_setting(session, user.id)
    api_key = payload.api_key.strip() if payload.api_key else None
    if not api_key and saved_setting is not None:
        api_key = decrypt_secret(saved_setting.encrypted_api_key)
    if not api_key:
        return AiSettingsTestResponse(
            ok=False,
            message="请先输入或保存 API Key",
            model=payload.model,
            base_url=base_url,
            latency_ms=None,
        )
    config = AIProviderConfig(
        api_key=api_key,
        base_url=base_url,
        model=payload.model.strip(),
        embedding_model="text-embedding-3-small",
        source="test",
    )

    started = time.perf_counter()
    try:
        await run_in_threadpool(_ping_openai, config)
    except Exception as exc:
        message = sanitize_ai_error(exc)
        await _record_test_result(session, user.id, False, message)
        return AiSettingsTestResponse(
            ok=False,
            message=message,
            model=config.model,
            base_url=base_url,
            latency_ms=int((time.perf_counter() - started) * 1000),
        )

    await _record_test_result(session, user.id, True, None)
    return AiSettingsTestResponse(
        ok=True,
        message="连接成功",
        model=config.model,
        base_url=base_url,
        latency_ms=int((time.perf_counter() - started) * 1000),
    )


async def _record_test_result(
    session: AsyncSession,
    user_id: str,
    is_valid: bool,
    error: Optional[str],
) -> None:
    setting = await _get_setting(session, user_id)
    if setting is None:
        return
    setting.is_valid = is_valid
    setting.last_tested_at = datetime.now(timezone.utc)
    setting.last_error = error
    await session.commit()


def _ping_openai(config: AIProviderConfig) -> None:
    client = openai_client(config)
    client.chat.completions.create(
        model=config.model,
        messages=[
            {"role": "system", "content": "只回复 ok。"},
            {"role": "user", "content": "ping"},
        ],
        max_tokens=2,
        temperature=0,
    )


async def _get_setting(session: AsyncSession, user_id: str) -> Optional[UserAiSetting]:
    result = await session.execute(select(UserAiSetting).where(UserAiSetting.user_id == user_id))
    return result.scalar_one_or_none()


def _to_read(setting: UserAiSetting) -> AiSettingsRead:
    return AiSettingsRead(
        provider=setting.provider,
        base_url=setting.base_url,
        model=setting.model,
        embedding_model=setting.embedding_model,
        api_key_configured=bool(setting.encrypted_api_key),
        api_key_hint=setting.api_key_hint,
        is_valid=setting.is_valid,
        last_tested_at=setting.last_tested_at,
        last_error=setting.last_error,
    )


def _clean_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
