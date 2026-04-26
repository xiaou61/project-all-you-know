from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Optional

from celery import Celery
from sqlalchemy import delete, update

from app.ai.config import resolve_ai_config
from app.analysis.graph import build_analysis_graph
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, init_db
from app.models import AnalysisArtifact, AnalysisJob, CodeChunk, Repository, WikiPage, WikiVersion

settings = get_settings()

celery_app = Celery("code_intelligence", broker=settings.redis_url, backend=settings.redis_url)


@celery_app.task(name="analysis.analyze_repository")
def analyze_repository(job_id: str) -> None:
    asyncio.run(_run_analysis(job_id))


async def _run_analysis(job_id: str) -> None:
    try:
        await init_db()
        async with AsyncSessionLocal() as session:
            job = await session.get(AnalysisJob, job_id)
            if job is None:
                return
            repository = await session.get(Repository, job.repository_id)
            if repository is None:
                return
            ai_config = await resolve_ai_config(session, job.requested_by_user_id)

            job.status = "running"
            job.stage = "starting"
            job.started_at = datetime.now(timezone.utc)
            repository.analysis_status = "running"
            await session.commit()

        graph = build_analysis_graph()
        initial_state = {
            "job_id": job_id,
            "repository_id": repository.id,
            "repository_url": repository.url,
            "repository_owner": repository.owner,
            "repository_name": repository.name,
            "workspace": str(settings.repository_workspace),
            "force_rebuild": job.force_rebuild,
            "previous_commit_sha": repository.last_commit_sha,
        }
        if ai_config is not None:
            initial_state["ai_config"] = ai_config.to_state()

        final_state = await _stream_graph_with_progress(graph, job_id, initial_state)
        await _publish_results(job_id, final_state)
    except Exception as exc:
        await _mark_failed(job_id, str(exc))
        return


async def _stream_graph_with_progress(graph, job_id: str, initial_state: dict) -> dict:
    final_state = dict(initial_state)
    for event in graph.stream(initial_state):
        if not event:
            continue
        node_name, update = next(iter(event.items()))
        if isinstance(update, dict):
            final_state.update(update)
            await _update_stage(job_id, update.get("stage") or node_name)
    return final_state


async def _update_stage(job_id: str, stage: str) -> None:
    async with AsyncSessionLocal() as session:
        job = await session.get(AnalysisJob, job_id)
        if job is None or job.status not in {"queued", "running"}:
            return
        job.status = "running"
        job.stage = stage
        await session.commit()


async def _publish_results(job_id: str, state: dict) -> None:
    async with AsyncSessionLocal() as session:
        job = await session.get(AnalysisJob, job_id)
        if job is None:
            return
        repository = await session.get(Repository, job.repository_id)
        if repository is None:
            return

        now = datetime.now(timezone.utc)
        repository.last_fetched_at = now
        repository.default_branch = state.get("default_branch")
        job.commit_sha = state.get("commit_sha")

        if state.get("skipped"):
            job.status = "skipped"
            job.stage = state.get("skip_reason") or "skipped"
            repository.analysis_status = "ready"
            job.finished_at = now
            await session.commit()
            return

        await session.execute(delete(AnalysisArtifact).where(AnalysisArtifact.analysis_job_id == job.id))
        await session.execute(delete(CodeChunk).where(CodeChunk.analysis_job_id == job.id))

        for artifact in state.get("artifacts", []):
            session.add(
                AnalysisArtifact(
                    repository_id=repository.id,
                    analysis_job_id=job.id,
                    artifact_type=artifact["artifact_type"],
                    schema_version=artifact.get("schema_version", "1.0"),
                    title=artifact.get("title"),
                    renderer=artifact.get("renderer"),
                    content=artifact["content"],
                )
            )

        for chunk in state.get("code_chunks", []):
            session.add(
                CodeChunk(
                    repository_id=repository.id,
                    analysis_job_id=job.id,
                    file_path=chunk["file_path"],
                    symbol_name=chunk.get("symbol_name"),
                    language=chunk.get("language"),
                    content=chunk["content"],
                    content_hash=chunk["content_hash"],
                    embedding=chunk.get("embedding"),
                    chunk_metadata=chunk.get("metadata", {}),
                )
            )

        await _publish_wiki_version(session, repository, job, state.get("wiki_version"), now)

        repository.last_commit_sha = state.get("commit_sha")
        repository.last_analyzed_at = now
        repository.analysis_status = "ready"
        job.status = "completed"
        job.stage = "completed"
        job.finished_at = now
        await session.commit()


async def _publish_wiki_version(
    session,
    repository: Repository,
    job: AnalysisJob,
    wiki_payload: Optional[dict],
    published_at: datetime,
) -> None:
    if not wiki_payload:
        return

    await session.execute(
        update(WikiVersion)
        .where(WikiVersion.repository_id == repository.id, WikiVersion.is_current.is_(True))
        .values(is_current=False)
    )

    pages = wiki_payload.get("pages", [])
    wiki_version = WikiVersion(
        repository_id=repository.id,
        analysis_job_id=job.id,
        commit_sha=wiki_payload.get("commit_sha"),
        schema_version=wiki_payload.get("schema_version", "1.0"),
        generator=wiki_payload.get("generator", "repo_wiki_v1"),
        is_current=True,
        page_count=len(pages),
        nav=wiki_payload.get("nav", []),
        source_artifacts=wiki_payload.get("source_artifacts", []),
    )
    session.add(wiki_version)
    await session.flush()

    for page in pages:
        session.add(
            WikiPage(
                repository_id=repository.id,
                wiki_version_id=wiki_version.id,
                page_type=page["page_type"],
                slug=page["slug"],
                title=page["title"],
                summary=page.get("summary"),
                body=page["body"],
                order_index=page.get("order", 0),
                source_artifacts=page.get("source_artifacts", []),
            )
        )

    repository.last_wiki_published_at = published_at


async def _mark_failed(job_id: str, error_message: str) -> None:
    async with AsyncSessionLocal() as session:
        job = await session.get(AnalysisJob, job_id)
        if job is None:
            return
        repository = await session.get(Repository, job.repository_id)
        if repository is not None:
            repository.analysis_status = "failed"
        job.status = "failed"
        job.stage = "failed"
        job.error_message = error_message[:2000]
        job.finished_at = datetime.now(timezone.utc)
        await session.commit()
