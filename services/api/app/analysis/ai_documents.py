from __future__ import annotations

import json
from typing import Any, Optional

from app.ai.config import ai_config_from_state, openai_client
from app.analysis.registries import artifact_metadata
from app.analysis.state import AnalysisState


def generate_project_documents(
    state: AnalysisState,
    wiki_version: dict[str, Any],
) -> dict[str, Any]:
    ai_result = _try_openai_documents(state, wiki_version)
    if ai_result:
        return _normalize_ai_result(ai_result, state, wiki_version)
    return {
        "generation_mode": "fallback",
        "project_document": build_fallback_project_document(state, wiki_version),
        "wiki_pages": wiki_version["pages"],
    }


def apply_generated_wiki_pages(
    wiki_version: dict[str, Any],
    generated_pages: list[dict[str, Any]],
    generation_mode: str,
) -> dict[str, Any]:
    pages_by_slug = {page["slug"]: page for page in generated_pages}
    pages = []
    for page in wiki_version["pages"]:
        generated = pages_by_slug.get(page["slug"])
        if not generated:
            pages.append(page)
            continue
        pages.append(
            {
                **page,
                "title": generated.get("title") or page["title"],
                "summary": generated.get("summary") or page["summary"],
                "body": _ensure_source_file_section(
                    generated.get("body") or page["body"],
                    _source_files_from_page(page),
                ),
                "generation_mode": generation_mode,
            }
        )
    return {
        **wiki_version,
        "generator": "ai_repo_wiki_v1" if generation_mode == "ai" else wiki_version["generator"],
        "pages": pages,
        "nav": [
            {
                "page_type": page["page_type"],
                "slug": page["slug"],
                "title": page["title"],
                "order": page["order"],
            }
            for page in pages
        ],
    }


def build_fallback_project_document(
    state: AnalysisState,
    wiki_version: dict[str, Any],
) -> dict[str, Any]:
    guide = state.get("project_guide", {})
    stack = state.get("stack_report", {})
    architecture = state.get("architecture_report", {})
    quality = state.get("quality_report", {})
    security = state.get("security_report", {})
    dependency_graph = state.get("dependency_graph", {})
    symbol_index = state.get("symbol_index", {})
    pages = {page["slug"]: page for page in wiki_version.get("pages", [])}
    summary = guide.get("summary") or f"{state['repository_owner']}/{state['repository_name']} 项目说明"
    body = "\n\n".join(
        [
            f"# {state['repository_owner']}/{state['repository_name']} 项目说明文档",
            summary,
            "## 项目定位",
            pages.get("overview", {}).get("summary") or summary,
            "## 技术栈",
            f"- 框架：{_format_list(stack.get('frameworks') or [])}",
            f"- 入口文件：{_format_list(stack.get('entrypoints') or [])}",
            f"- 启动命令：{_format_commands(stack.get('commands') or {})}",
            "## 目录结构",
            pages.get("directory-structure", {}).get("summary") or "暂未识别目录结构。",
            "## 架构理解",
            f"- 架构风格：{architecture.get('style') or '暂未识别'}",
            _component_lines(architecture.get("components") or []),
            "## 核心模块与流程",
            f"- 符号数量：{(symbol_index.get('summary') or {}).get('symbol_count', '未知')}",
            f"- API 线索：{(symbol_index.get('summary') or {}).get('api_route_count', '未知')}",
            f"- 内部依赖边：{(dependency_graph.get('summary') or {}).get('internal_edge_count', '未知')}",
            "## 接口、数据与部署",
            f"- 路由线索：{pages.get('api', {}).get('summary') or '暂未识别'}",
            f"- 数据模型：{pages.get('data-model', {}).get('summary') or '暂未识别'}",
            f"- 配置部署：{pages.get('config-deploy', {}).get('summary') or '暂未识别'}",
            "## 质量与安全",
            f"- 质量分：{quality.get('score', '未知')}",
            f"- 质量问题数：{len(quality.get('issues') or [])}",
            f"- 安全提示数：{len(security.get('findings') or [])}",
            "## 扩展建议",
            pages.get("extension-guide", {}).get("summary") or "优先围绕架构边界、质量规则和安全扫描扩展。",
            "## 推荐阅读路径",
            _bullet_list(guide.get("recommended_reading") or []),
            "## 不确定点",
            "本说明只基于仓库文件、符号、依赖和配置证据生成，未执行仓库代码。",
        ]
    )
    return {
        "title": "项目说明文档",
        "summary": summary,
        "body": body,
        "generation_mode": "fallback",
        "source_artifacts": artifact_metadata(
            [
                "project_guide",
                "stack_report",
                "architecture_report",
                "dependency_graph",
                "symbol_index",
                "quality_report",
                "security_report",
            ]
        ),
    }


def _try_openai_documents(
    state: AnalysisState,
    wiki_version: dict[str, Any],
) -> Optional[dict[str, Any]]:
    ai_config = ai_config_from_state(state)
    if not ai_config:
        return None

    payload = _build_prompt_payload(state, wiki_version)
    try:
        client = openai_client(ai_config)
        response = client.chat.completions.create(
            model=ai_config.model,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是 DeepWiki 风格的资深代码库研究员、软件架构师和技术文档作者。"
                        "你的任务是直接基于仓库证据写出中文项目说明文档和多页 Wiki。"
                        "重点不是泛泛总结，而是解释模块关系、架构边界、核心流程、"
                        "关键文件、证据来源、风险、不确定点和下一步追问。"
                        "不要声称运行过项目，不要编造不存在的文件、接口或依赖。"
                        "输出必须是 JSON，不要输出 Markdown 代码块。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(payload, ensure_ascii=False),
                },
            ],
            temperature=0.2,
        )
        content = response.choices[0].message.content
        if not content:
            return None
        return json.loads(_strip_json_fence(content))
    except Exception:
        return None


def _build_prompt_payload(state: AnalysisState, wiki_version: dict[str, Any]) -> dict[str, Any]:
    code_chunks = state.get("code_chunks", [])[:24]
    compact_chunks = [
        {
            "file_path": chunk.get("file_path"),
            "language": chunk.get("language"),
            "symbol_name": chunk.get("symbol_name"),
            "content": (chunk.get("content") or "")[:2200],
        }
        for chunk in code_chunks
    ]
    return {
        "task": (
            "请生成两个成品："
            "1. project_document：完整项目说明文档，适合新人和维护者快速理解项目；"
            "2. wiki_pages：覆盖给定 slug 的 Wiki 页面正文，风格接近代码库知识库。"
        ),
        "output_schema": {
            "project_document": {
                "title": "string",
                "summary": "string",
                "body": "markdown string",
            },
            "wiki_pages": [
                {
                    "slug": "one of expected_wiki_pages.slug",
                    "title": "string",
                    "summary": "string",
                    "body": "markdown string",
                }
            ],
        },
        "repository": {
            "name": f"{state['repository_owner']}/{state['repository_name']}",
            "url": state["repository_url"],
            "commit_sha": state.get("commit_sha"),
        },
        "expected_wiki_pages": [
            {
                "slug": page["slug"],
                "title": page["title"],
                "source_files": _source_files_from_page(page),
                "draft": page["body"][:1200],
            }
            for page in wiki_version.get("pages", [])
        ],
        "evidence": {
            "file_inventory": state.get("inventory", {}),
            "stack_report": state.get("stack_report", {}),
            "dependency_graph": state.get("dependency_graph", {}),
            "symbol_index_summary": (state.get("symbol_index") or {}).get("summary", {}),
            "symbols": (state.get("symbol_index") or {}).get("symbols", [])[:160],
            "symbol_modules": (state.get("symbol_index") or {}).get("modules", [])[:40],
            "api_surface": (state.get("symbol_index") or {}).get("api_surface", [])[:80],
            "architecture_report": state.get("architecture_report", {}),
            "quality_report": state.get("quality_report", {}),
            "security_report": state.get("security_report", {}),
            "insight_report": state.get("insight_report", {}),
            "important_code_chunks": compact_chunks,
        },
        "writing_rules": [
            "用中文写作。",
            "像 DeepWiki 风格的代码库知识库，不要像普通扫描报告。",
            "项目说明文档需要按背景、技术栈、架构图谱、关键流程、模块、接口、数据、部署、质量、安全、扩展建议组织。",
            "每个 Wiki 页面都要包含：页面目标、关键结论、关键文件、证据来源、文件/模块引用、新人阅读建议、不确定点。",
            "每个 Wiki 页面开头必须先写 `## Relevant source files`，列出用于生成该页的源码文件路径和作用。",
            "架构、核心模块、核心流程页面必须解释组件之间为什么有关联，而不是只列清单。",
            "架构、核心流程、依赖关系页面可以使用 Mermaid 图，但图中的节点和关系必须能从证据中推导。",
            "尽量给出“从哪个文件读到哪个文件”的阅读路线。",
            "每个关键判断尽量带文件路径、artifact 或模块来源。",
            "如果证据不足，明确写“暂未从仓库证据中确认”。",
            "不要给出需要执行仓库代码才能确认的结论。",
        ],
    }


def _normalize_ai_result(
    result: dict[str, Any],
    state: AnalysisState,
    wiki_version: dict[str, Any],
) -> dict[str, Any]:
    fallback_document = build_fallback_project_document(state, wiki_version)
    raw_document = result.get("project_document") or {}
    project_document = {
        **fallback_document,
        "title": raw_document.get("title") or fallback_document["title"],
        "summary": raw_document.get("summary") or fallback_document["summary"],
        "body": raw_document.get("body") or fallback_document["body"],
        "generation_mode": "ai",
    }

    expected_slugs = {page["slug"] for page in wiki_version.get("pages", [])}
    wiki_pages = []
    for page in result.get("wiki_pages") or []:
        if page.get("slug") not in expected_slugs:
            continue
        body = page.get("body")
        if not body:
            continue
        wiki_pages.append(
            {
                "slug": page["slug"],
                "title": page.get("title"),
                "summary": page.get("summary"),
                "body": body,
            }
        )
    return {
        "generation_mode": "ai",
        "project_document": project_document,
        "wiki_pages": wiki_pages or wiki_version["pages"],
    }


def _strip_json_fence(value: str) -> str:
    stripped = value.strip()
    if stripped.startswith("```json"):
        return stripped.removeprefix("```json").removesuffix("```").strip()
    if stripped.startswith("```"):
        return stripped.removeprefix("```").removesuffix("```").strip()
    return stripped


def _source_files_from_page(page: dict[str, Any]) -> list[dict[str, str]]:
    files: list[dict[str, str]] = []
    for source in page.get("source_artifacts") or []:
        raw_files = source.get("files") if isinstance(source, dict) else None
        if not isinstance(raw_files, list):
            continue
        for item in raw_files:
            if not isinstance(item, dict) or not item.get("path"):
                continue
            files.append(
                {
                    "path": str(item["path"]),
                    "kind": str(item.get("kind") or "source"),
                    "reason": str(item.get("reason") or "源码证据"),
                }
            )
    return files


def _ensure_source_file_section(body: str, source_files: list[dict[str, str]]) -> str:
    if not source_files or "Relevant source files" in body or "相关源码文件" in body:
        return body
    lines = [
        "## Relevant source files",
        *[
            f"- `{source['path']}`：{source.get('reason') or source.get('kind') or '源码证据'}"
            for source in source_files
        ],
    ]
    section = "\n".join(lines)
    body_lines = body.split("\n")
    if body_lines and body_lines[0].startswith("# "):
        return "\n".join([body_lines[0], "", section, "", *body_lines[1:]]).strip()
    return "\n\n".join([section, body]).strip()


def _format_list(items: list[Any]) -> str:
    values = [str(item) for item in items if item]
    return "、".join(values) if values else "暂未识别"


def _format_commands(commands: dict[str, Any]) -> str:
    if not commands:
        return "暂未识别"
    return "；".join(f"{name}: {command}" for name, command in commands.items())


def _component_lines(components: list[dict[str, Any]]) -> str:
    if not components:
        return "- 暂未识别明确组件"
    return "\n".join(
        f"- {component.get('name', '未知组件')}：{component.get('description', '暂无描述')}"
        for component in components[:8]
    )


def _bullet_list(items: list[Any]) -> str:
    if not items:
        return "- 暂未识别"
    return "\n".join(f"- `{item}`" for item in items[:12])
