from __future__ import annotations

import json
import re
from typing import Optional

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis.registries import list_artifact_schemas
from app.core.config import get_settings
from app.models import AnalysisArtifact, AnalysisJob, CodeChunk, WikiPage, WikiVersion


async def retrieve_repository_context(
    session: AsyncSession,
    repository_id: str,
    question: str,
) -> list[dict]:
    settings = get_settings()
    latest_job = await _latest_finished_job(session, repository_id)
    if latest_job is None:
        return []

    artifacts_result = await session.execute(
        select(AnalysisArtifact).where(AnalysisArtifact.analysis_job_id == latest_job.id)
    )
    artifacts = list(artifacts_result.scalars().all())
    artifact_context = _rank_artifacts(artifacts, question)
    wiki_context = await _rank_wiki_pages(session, repository_id, question)

    terms = _keywords(question)
    chunk_query = (
        select(CodeChunk)
        .where(CodeChunk.analysis_job_id == latest_job.id)
        .order_by(desc(CodeChunk.created_at))
        .limit(80)
    )
    chunk_result = await session.execute(chunk_query)
    chunks = _rank_chunks(list(chunk_result.scalars().all()), terms)

    context: list[dict] = wiki_context[:4]
    context.extend(artifact_context[:4])
    context.extend(chunks[: settings.max_chat_context_items])
    return context[: settings.max_chat_context_items + 8]


async def _latest_finished_job(session: AsyncSession, repository_id: str) -> Optional[AnalysisJob]:
    result = await session.execute(
        select(AnalysisJob)
        .where(AnalysisJob.repository_id == repository_id, AnalysisJob.status == "completed")
        .order_by(desc(AnalysisJob.finished_at))
        .limit(1)
    )
    return result.scalar_one_or_none()


def _rank_artifacts(artifacts: list[AnalysisArtifact], question: str) -> list[dict]:
    preferred = _artifact_priority()
    ranked: list[dict] = []
    lower_question = question.lower()
    for artifact in artifacts:
        serialized = json.dumps(artifact.content, ensure_ascii=False)
        score = 0
        if artifact.artifact_type in preferred:
            score += 20 - preferred.index(artifact.artifact_type)
        if "安全" in lower_question and artifact.artifact_type == "security_report":
            score += 20
        if "质量" in lower_question and artifact.artifact_type == "quality_report":
            score += 20
        if any(word in lower_question for word in ["风险", "问题", "优先", "治理", "漏洞"]) and artifact.artifact_type == "insight_report":
            score += 28
        if any(word in lower_question for word in ["接口", "api", "路由"]) and artifact.artifact_type == "api_surface":
            score += 24
        if any(word in lower_question for word in ["函数", "类", "组件", "symbol"]) and artifact.artifact_type == "symbol_index":
            score += 24
        ranked.append(
            {
                "kind": "artifact",
                "title": artifact.artifact_type,
                "content": serialized[:4000],
                "citation": {"artifact_type": artifact.artifact_type},
                "score": score,
            }
        )
    return sorted(ranked, key=lambda item: item["score"], reverse=True)


async def _rank_wiki_pages(
    session: AsyncSession,
    repository_id: str,
    question: str,
) -> list[dict]:
    result = await session.execute(
        select(WikiPage)
        .join(WikiVersion, WikiVersion.id == WikiPage.wiki_version_id)
        .where(WikiVersion.repository_id == repository_id, WikiVersion.is_current.is_(True))
        .order_by(WikiPage.order_index)
    )
    pages = list(result.scalars().all())
    terms = _keywords(question)
    lower_question = question.lower()
    ranked: list[dict] = []
    for page in pages:
        haystack = f"{page.title}\n{page.slug}\n{page.summary or ''}\n{page.body}".lower()
        score = max(0, 40 - page.order_index)
        score += sum(6 for term in terms if term.lower() in haystack)
        if any(word in lower_question for word in ["启动", "运行", "部署", "安装"]):
            score += 25 if page.page_type in {"quick_start", "config_deploy"} else 0
        if any(word in lower_question for word in ["架构", "模块", "数据流", "依赖"]):
            if page.page_type in {
                "architecture",
                "core_modules",
                "core_flows",
                "dependencies",
                "reading_path",
            }:
                score += 25
        if any(word in lower_question for word in ["数据", "模型", "schema", "数据库"]):
            score += 25 if page.page_type == "data_model" else 0
        if any(word in lower_question for word in ["接口", "api", "路由"]):
            score += 25 if page.page_type == "api" else 0
        if any(word in lower_question for word in ["安全", "漏洞", "密钥"]):
            score += 25 if page.page_type == "security" else 0
        if any(word in lower_question for word in ["质量", "治理", "坏味道"]):
            score += 25 if page.page_type == "quality" else 0
        if any(word in lower_question for word in ["更新", "commit", "版本"]):
            score += 25 if page.page_type == "update_history" else 0
        ranked.append(
            {
                "kind": "wiki",
                "title": page.title,
                "content": page.body[:5000],
                "citation": {"wiki_page": page.slug, "title": page.title},
                "score": score,
            }
        )
    return sorted(ranked, key=lambda item: item["score"], reverse=True)


def _artifact_priority() -> list[str]:
    return [schema.artifact_type for schema in list_artifact_schemas()]


def _rank_chunks(chunks: list[CodeChunk], terms: list[str]) -> list[dict]:
    ranked: list[dict] = []
    for chunk in chunks:
        haystack = f"{chunk.file_path}\n{chunk.content}".lower()
        score = sum(1 for term in terms if term.lower() in haystack)
        if score == 0 and terms:
            continue
        ranked.append(
            {
                "kind": "code",
                "title": chunk.file_path,
                "content": chunk.content[:3000],
                "citation": {"file_path": chunk.file_path},
                "score": score,
            }
        )
    return sorted(ranked, key=lambda item: item["score"], reverse=True)


def _keywords(question: str) -> list[str]:
    words = re.findall(r"[\w\u4e00-\u9fff]{2,}", question)
    stop = {"这个", "项目", "代码", "什么", "如何", "怎么", "一下"}
    return [word for word in words if word not in stop][:8]
