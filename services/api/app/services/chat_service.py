from __future__ import annotations

import json
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.config import AIProviderConfig, openai_client, resolve_ai_config
from app.models import ChatMessage, ChatSession, Repository, User
from app.retrieval.retriever import retrieve_repository_context


async def answer_repository_question(
    session: AsyncSession,
    user: User,
    repository: Repository,
    message: str,
    session_id: Optional[str],
) -> tuple[str, str, list[dict]]:
    chat_session = await _get_or_create_session(session, user, repository, session_id)
    context = await retrieve_repository_context(session, repository.id, message)
    ai_config = await resolve_ai_config(session, user.id)

    user_message = ChatMessage(session_id=chat_session.id, role="user", content=message)
    session.add(user_message)

    answer = _try_openai_answer(repository, message, context, ai_config) or _fallback_answer(
        repository,
        message,
        context,
    )
    citations = [item["citation"] for item in context if item.get("citation")]
    assistant_message = ChatMessage(
        session_id=chat_session.id,
        role="assistant",
        content=answer,
        citations=citations,
    )
    session.add(assistant_message)
    await session.commit()
    return chat_session.id, answer, citations


async def _get_or_create_session(
    session: AsyncSession,
    user: User,
    repository: Repository,
    session_id: Optional[str],
) -> ChatSession:
    if session_id:
        existing = await session.get(ChatSession, session_id)
        if existing and existing.user_id == user.id and existing.repository_id == repository.id:
            return existing

    chat_session = ChatSession(
        user_id=user.id,
        repository_id=repository.id,
        title=f"{repository.owner}/{repository.name}",
    )
    session.add(chat_session)
    await session.flush()
    return chat_session


def _try_openai_answer(
    repository: Repository,
    question: str,
    context: list[dict],
    ai_config: Optional[AIProviderConfig],
) -> Optional[str]:
    if not ai_config:
        return None

    try:
        client = openai_client(ai_config)
        response = client.chat.completions.create(
            model=ai_config.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是代码项目理解助手。请只基于提供的仓库上下文回答，"
                        "用中文，简洁准确，并尽量引用文件路径或 artifact 类型。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "repository": f"{repository.owner}/{repository.name}",
                            "question": question,
                            "context": context,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content
    except Exception:
        return None


def _fallback_answer(repository: Repository, question: str, context: list[dict]) -> str:
    if not context:
        return (
            f"仓库 {repository.owner}/{repository.name} 还没有可用的分析上下文。"
            "请等待后台分析完成后再提问。"
        )

    citations = []
    for item in context[:5]:
        citation = item.get("citation", {})
        citations.append(
            citation.get("file_path")
            or citation.get("artifact_type")
            or citation.get("wiki_page")
            or item["title"]
        )
    joined = "、".join(citations)
    return (
        f"我已经基于当前分析结果检索了和“{question}”相关的上下文。"
        f"第一版本地回答会优先参考：{joined}。在首页配置 OpenAI Base URL 和 API Key 后，"
        "这里会返回更完整的 AI 解释和修改建议。"
    )
