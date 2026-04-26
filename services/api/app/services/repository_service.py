from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.code_intelligence.repository_url import (
    ensure_public_github_repository_available,
    parse_github_repository_url,
)
from app.models import Repository, User, UserRepository
from app.services.job_service import create_analysis_job, enqueue_analysis_job


async def add_repository_for_user(
    session: AsyncSession,
    user: User,
    raw_url: str,
) -> tuple[Repository, str]:
    parsed = parse_github_repository_url(raw_url)
    ensure_public_github_repository_available(parsed)
    result = await session.execute(
        select(Repository).where(
            and_(
                Repository.provider == "github",
                Repository.owner == parsed.owner,
                Repository.name == parsed.name,
            )
        )
    )
    repository = result.scalar_one_or_none()
    if repository is None:
        repository = Repository(
            provider="github",
            owner=parsed.owner,
            name=parsed.name,
            url=parsed.url,
            analysis_status="pending",
        )
        session.add(repository)
        await session.flush()

    link_result = await session.execute(
        select(UserRepository).where(
            and_(
                UserRepository.user_id == user.id,
                UserRepository.repository_id == repository.id,
            )
        )
    )
    if link_result.scalar_one_or_none() is None:
        session.add(UserRepository(user_id=user.id, repository_id=repository.id))

    job = await create_analysis_job(session, repository, user)
    await session.commit()
    enqueue_analysis_job(job.id)
    return repository, job.id
