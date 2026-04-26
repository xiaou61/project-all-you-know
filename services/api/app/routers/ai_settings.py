from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models import User
from app.schemas import AiSettingsRead, AiSettingsTestRequest, AiSettingsTestResponse, AiSettingsUpsertRequest
from app.services.ai_settings_service import read_ai_settings, test_ai_settings, upsert_ai_settings

router = APIRouter(prefix="/api/ai-settings", tags=["ai-settings"])


@router.get("", response_model=AiSettingsRead)
async def get_ai_settings(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> AiSettingsRead:
    return await read_ai_settings(session, user)


@router.put("", response_model=AiSettingsRead)
async def save_ai_settings(
    payload: AiSettingsUpsertRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> AiSettingsRead:
    return await upsert_ai_settings(session, user, payload)


@router.post("/test", response_model=AiSettingsTestResponse)
async def test_ai_settings_connection(
    payload: AiSettingsTestRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> AiSettingsTestResponse:
    return await test_ai_settings(session, user, payload)

