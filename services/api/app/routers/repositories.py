from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import and_, delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import ApiError
from app.core.security import get_current_user
from app.models import (
    AnalysisArtifact,
    AnalysisJob,
    ChatMessage,
    ChatSession,
    CodeChunk,
    Repository,
    User,
    UserRepository,
    WikiPage,
    WikiVersion,
)
from app.schemas import (
    AnalysisJobRead,
    ArtifactRead,
    RepositoryCreateRequest,
    RepositoryDetail,
    RepositoryRead,
    RepositoryRefreshRequest,
    WikiPageRead,
    WikiVersionRead,
)
from app.services.job_service import create_analysis_job, enqueue_analysis_job
from app.services.repository_service import add_repository_for_user

router = APIRouter(prefix="/api/repositories", tags=["repositories"])


@router.post("", response_model=RepositoryDetail)
async def create_repository(
    payload: RepositoryCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> RepositoryDetail:
    repository, job_id = await add_repository_for_user(session, user, payload.url)
    await session.refresh(repository)
    job = await session.get(AnalysisJob, job_id)
    return _repository_detail(repository, job, [], None, [])


@router.get("", response_model=list[RepositoryRead])
async def list_repositories(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[RepositoryRead]:
    result = await session.execute(
        select(Repository)
        .join(UserRepository, UserRepository.repository_id == Repository.id)
        .where(UserRepository.user_id == user.id)
        .order_by(desc(Repository.updated_at))
    )
    return [RepositoryRead.model_validate(repository) for repository in result.scalars().all()]


@router.get("/{repository_id}", response_model=RepositoryDetail)
async def get_repository(
    repository_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> RepositoryDetail:
    repository = await _get_user_repository(session, user, repository_id)
    latest_job = await _get_latest_job(session, repository.id)
    artifacts = await _get_latest_artifacts(session, repository.id)
    wiki_version, wiki_pages = await _get_latest_wiki(session, repository.id)
    return _repository_detail(repository, latest_job, artifacts, wiki_version, wiki_pages)


@router.post("/{repository_id}/refresh", response_model=AnalysisJobRead)
async def refresh_repository(
    repository_id: str,
    payload: RepositoryRefreshRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> AnalysisJobRead:
    repository = await _get_user_repository(session, user, repository_id)
    job = await create_analysis_job(session, repository, user, payload.force_rebuild)
    await session.commit()
    enqueue_analysis_job(job.id)
    await session.refresh(job)
    return AnalysisJobRead.model_validate(job)


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    repository_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Response:
    repository = await _get_user_repository(session, user, repository_id)

    await _delete_user_chat_sessions(session, user.id, repository.id)
    await session.execute(
        delete(UserRepository).where(
            and_(
                UserRepository.user_id == user.id,
                UserRepository.repository_id == repository.id,
            )
        )
    )
    await session.flush()

    remaining_links = await session.scalar(
        select(func.count(UserRepository.id)).where(UserRepository.repository_id == repository.id)
    )
    if remaining_links == 0:
        await _delete_repository_graph(session, repository.id)

    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{repository_id}/jobs", response_model=list[AnalysisJobRead])
async def list_jobs(
    repository_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[AnalysisJobRead]:
    repository = await _get_user_repository(session, user, repository_id)
    result = await session.execute(
        select(AnalysisJob)
        .where(AnalysisJob.repository_id == repository.id)
        .order_by(desc(AnalysisJob.created_at))
        .limit(20)
    )
    return [AnalysisJobRead.model_validate(job) for job in result.scalars().all()]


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


async def _delete_user_chat_sessions(
    session: AsyncSession,
    user_id: str,
    repository_id: str,
) -> None:
    session_ids = select(ChatSession.id).where(
        and_(
            ChatSession.user_id == user_id,
            ChatSession.repository_id == repository_id,
        )
    )
    await session.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
    await session.execute(
        delete(ChatSession).where(
            and_(
                ChatSession.user_id == user_id,
                ChatSession.repository_id == repository_id,
            )
        )
    )


async def _delete_repository_graph(session: AsyncSession, repository_id: str) -> None:
    session_ids = select(ChatSession.id).where(ChatSession.repository_id == repository_id)
    await session.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
    await session.execute(delete(ChatSession).where(ChatSession.repository_id == repository_id))
    await session.execute(delete(WikiPage).where(WikiPage.repository_id == repository_id))
    await session.execute(delete(WikiVersion).where(WikiVersion.repository_id == repository_id))
    await session.execute(delete(CodeChunk).where(CodeChunk.repository_id == repository_id))
    await session.execute(delete(AnalysisArtifact).where(AnalysisArtifact.repository_id == repository_id))
    await session.execute(delete(AnalysisJob).where(AnalysisJob.repository_id == repository_id))
    await session.execute(delete(Repository).where(Repository.id == repository_id))


async def _get_latest_job(session: AsyncSession, repository_id: str) -> Optional[AnalysisJob]:
    result = await session.execute(
        select(AnalysisJob)
        .where(AnalysisJob.repository_id == repository_id)
        .order_by(desc(AnalysisJob.created_at))
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _get_latest_artifacts(
    session: AsyncSession,
    repository_id: str,
) -> list[AnalysisArtifact]:
    latest_job = await _get_latest_job(session, repository_id)
    if latest_job is None:
        return []
    result = await session.execute(
        select(AnalysisArtifact)
        .where(AnalysisArtifact.analysis_job_id == latest_job.id)
        .order_by(AnalysisArtifact.artifact_type)
    )
    return list(result.scalars().all())


async def _get_latest_wiki(
    session: AsyncSession,
    repository_id: str,
) -> tuple[Optional[WikiVersion], list[WikiPage]]:
    result = await session.execute(
        select(WikiVersion)
        .where(WikiVersion.repository_id == repository_id, WikiVersion.is_current.is_(True))
        .order_by(desc(WikiVersion.created_at))
        .limit(1)
    )
    wiki_version = result.scalar_one_or_none()
    if wiki_version is None:
        return None, []

    pages_result = await session.execute(
        select(WikiPage)
        .where(WikiPage.wiki_version_id == wiki_version.id)
        .order_by(WikiPage.order_index)
    )
    return wiki_version, list(pages_result.scalars().all())


def _repository_detail(
    repository: Repository,
    latest_job: Optional[AnalysisJob],
    artifacts: list[AnalysisArtifact],
    wiki_version: Optional[WikiVersion],
    wiki_pages: list[WikiPage],
) -> RepositoryDetail:
    wiki = None
    if wiki_version is not None:
        wiki = WikiVersionRead(
            id=wiki_version.id,
            repository_id=wiki_version.repository_id,
            analysis_job_id=wiki_version.analysis_job_id,
            commit_sha=wiki_version.commit_sha,
            schema_version=wiki_version.schema_version,
            generator=wiki_version.generator,
            page_count=wiki_version.page_count,
            nav=wiki_version.nav,
            source_artifacts=wiki_version.source_artifacts,
            created_at=wiki_version.created_at,
            updated_at=wiki_version.updated_at,
            pages=[WikiPageRead.model_validate(page) for page in wiki_pages],
        )
    return RepositoryDetail(
        **RepositoryRead.model_validate(repository).model_dump(),
        latest_job=AnalysisJobRead.model_validate(latest_job) if latest_job else None,
        artifacts=[ArtifactRead.model_validate(artifact) for artifact in artifacts],
        wiki_version=wiki,
    )
