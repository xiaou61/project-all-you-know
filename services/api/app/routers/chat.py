from fastapi import APIRouter, Depends
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import ApiError
from app.core.security import get_current_user
from app.models import Repository, User, UserRepository
from app.schemas import ChatRequest, ChatResponse
from app.services.chat_service import answer_repository_question

router = APIRouter(prefix="/api/repositories", tags=["chat"])


@router.post("/{repository_id}/chat", response_model=ChatResponse)
async def chat_with_repository(
    repository_id: str,
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ChatResponse:
    repository = await _get_user_repository(session, user, repository_id)
    session_id, answer, citations = await answer_repository_question(
        session=session,
        user=user,
        repository=repository,
        message=payload.message,
        session_id=payload.session_id,
    )
    return ChatResponse(session_id=session_id, message=answer, citations=citations)


async def _get_user_repository(
    session: AsyncSession,
    user: User,
    repository_id: str,
) -> Repository:
    result = await session.execute(
        select(Repository)
        .join(UserRepository, UserRepository.repository_id == Repository.id)
        .where(
            and_(
                Repository.id == repository_id,
                UserRepository.user_id == user.id,
            )
        )
    )
    repository = result.scalar_one_or_none()
    if repository is None:
        raise ApiError(404, "仓库不存在")
    return repository

