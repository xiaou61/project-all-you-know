from __future__ import annotations

import threading
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import AnalysisJob, Repository, User


async def create_analysis_job(
    session: AsyncSession,
    repository: Repository,
    requested_by: Optional[User],
    force_rebuild: bool = False,
) -> AnalysisJob:
    job = AnalysisJob(
        repository_id=repository.id,
        requested_by_user_id=requested_by.id if requested_by else None,
        status="queued",
        stage="queued",
        force_rebuild=force_rebuild,
    )
    repository.analysis_status = "queued"
    session.add(job)
    await session.flush()
    return job


def enqueue_analysis_job(job_id: str) -> None:
    from app.worker import analyze_repository

    settings = get_settings()
    if settings.analysis_execution_mode == "local":
        thread = threading.Thread(target=analyze_repository, args=(job_id,), daemon=True)
        thread.start()
        return

    analyze_repository.delay(job_id)
