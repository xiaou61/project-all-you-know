from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.analysis.state import AnalysisState


def build_understanding_report(
    state: AnalysisState,
    wiki_version: dict[str, Any],
    generation_mode: str,
) -> dict[str, Any]:
    inventory = state.get("inventory", {})
    files = inventory.get("files") or []
    skipped = inventory.get("skipped") or []
    blocked_skipped = [item for item in skipped if item.get("reason") != "ignored"]
    ignored_files = len(skipped) - len(blocked_skipped)
    text_files = [file for file in files if file.get("is_text")]
    chunks = state.get("code_chunks", [])
    indexed_paths = sorted({chunk.get("file_path") for chunk in chunks if chunk.get("file_path")})
    source_references = _source_references(state)
    wiki_plan = _wiki_plan(wiki_version)
    wiki_catalog = _wiki_catalog(wiki_version, wiki_plan, source_references)
    suggested_questions = _suggested_questions(state, wiki_version)

    scanned_files = int(inventory.get("total_files") or len(files))
    skipped_files = len(skipped)
    total_seen = scanned_files + len(blocked_skipped)
    scan_coverage = _percent(scanned_files, total_seen)
    context_coverage = _percent(len(indexed_paths), max(len(text_files), scanned_files))
    evidence_coverage = _percent(len(source_references), max(len(wiki_plan), 1))
    understanding_score = round(
        scan_coverage * 0.35
        + context_coverage * 0.25
        + min(100, len(wiki_plan) * 5) * 0.15
        + min(100, len(source_references) * 6) * 0.15
        + (100 if generation_mode == "ai" else 55) * 0.10
    )

    return {
        "summary": _summary(understanding_score, context_coverage, len(wiki_plan), generation_mode),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_mode": generation_mode,
        "repository": f"{state.get('repository_owner')}/{state.get('repository_name')}",
        "commit_sha": state.get("commit_sha"),
        "coverage": {
            "understanding_score": understanding_score,
            "scan_coverage_percent": scan_coverage,
            "context_coverage_percent": context_coverage,
            "evidence_coverage_percent": evidence_coverage,
            "scanned_files": scanned_files,
            "text_files": len(text_files),
            "indexed_files": len(indexed_paths),
            "indexed_chunks": len(chunks),
            "skipped_files": skipped_files,
            "ignored_files": ignored_files,
            "blocked_files": len(blocked_skipped),
            "skipped_reasons": _reason_counts(skipped),
        },
        "wiki_plan": wiki_plan,
        "wiki_catalog": wiki_catalog,
        "source_references": source_references,
        "suggested_questions": suggested_questions,
        "limitations": _limitations(state, context_coverage, skipped),
        "benchmarks": [
            {
                "product": "DeepWiki",
                "principle": "把文档、架构图、源码链接和 Ask 能力合在一起。",
                "implemented_as": "wiki_plan、source_references、suggested_questions",
            },
            {
                "product": "Sourcegraph Cody",
                "principle": "回答质量取决于可检索上下文和代码图谱。",
                "implemented_as": "coverage、dependency_graph、source_references",
            },
            {
                "product": "Cursor",
                "principle": "索引状态要可见，用户需要知道 AI 理解边界。",
                "implemented_as": "scan_coverage_percent、context_coverage_percent、limitations",
            },
        ],
    }


def _summary(score: int, context_coverage: int, page_count: int, generation_mode: str) -> str:
    mode = "AI 已参与生成" if generation_mode == "ai" else "当前使用规则兜底生成"
    return (
        f"理解度 {score}/100，已生成 {page_count} 个 Wiki 页面，"
        f"AI 上下文覆盖约 {context_coverage}%。{mode}。"
    )


def _wiki_plan(wiki_version: dict[str, Any]) -> list[dict[str, Any]]:
    pages = sorted(wiki_version.get("pages") or [], key=lambda page: page.get("order", 0))
    plan = []
    for page in pages:
        artifacts = page.get("source_artifacts") or []
        artifact_names = [
            str(artifact.get("artifact_type") or artifact.get("title"))
            for artifact in artifacts
            if artifact.get("artifact_type") or artifact.get("title")
        ]
        plan.append(
            {
                "slug": page.get("slug"),
                "title": page.get("title"),
                "goal": page.get("summary") or "解释该主题下的代码库证据。",
                "evidence": artifact_names,
                "source_files": _source_files_from_page(page),
                "confidence": _confidence(artifact_names, page.get("body")),
            }
        )
    return plan


def _wiki_catalog(
    wiki_version: dict[str, Any],
    wiki_plan: list[dict[str, Any]],
    source_references: list[dict[str, str]],
) -> dict[str, Any]:
    page_index = {str(page.get("slug")): page for page in wiki_plan if page.get("slug")}
    sections = [
        {
            "id": "start-here",
            "title": "Start Here",
            "description": "先理解项目目的、运行方式和目录入口。",
            "pages": ["overview", "project-document", "quick-start", "directory-structure"],
        },
        {
            "id": "system-design",
            "title": "Architecture",
            "description": "从组件、核心流程和依赖关系看系统如何运转。",
            "pages": ["architecture", "core-modules", "core-flows", "dependencies"],
        },
        {
            "id": "implementation",
            "title": "Implementation",
            "description": "定位接口、数据模型、配置部署和自动化线索。",
            "pages": ["api", "data-model", "config-deploy", "ai-analysis"],
        },
        {
            "id": "governance",
            "title": "Governance",
            "description": "质量、安全、扩展和更新记录，服务后续扫描能力。",
            "pages": ["quality", "security", "extension-guide", "reading-path", "update-history"],
        },
    ]
    available_slugs = set(page_index)
    root_sections = []
    for section in sections:
        pages = [slug for slug in section["pages"] if slug in available_slugs]
        if pages:
            root_sections.append({**section, "pages": pages})

    source_index: dict[str, dict[str, Any]] = {}
    for page in wiki_plan:
        slug = str(page.get("slug") or "")
        for source in page.get("source_files") or []:
            path = source.get("path")
            if not path:
                continue
            entry = source_index.setdefault(
                str(path),
                {
                    "path": str(path),
                    "kind": source.get("kind") or "source",
                    "reason": source.get("reason") or "源码证据",
                    "pages": [],
                },
            )
            if slug and slug not in entry["pages"]:
                entry["pages"].append(slug)
    for reference in source_references:
        path = reference.get("path")
        if not path:
            continue
        source_index.setdefault(
            path,
            {
                "path": path,
                "kind": reference.get("kind") or "source",
                "reason": reference.get("reason") or "源码证据",
                "pages": [],
            },
        )

    enriched_page_index = {}
    for section in root_sections:
        for index, slug in enumerate(section["pages"]):
            page = page_index.get(slug)
            if not page:
                continue
            enriched_page_index[slug] = {
                **page,
                "section_id": section["id"],
                "importance": _page_importance(slug),
                "related_pages": _related_pages(slug, section["pages"], index),
            }

    return {
        "schema_version": "1.0",
        "repository": wiki_version.get("repository"),
        "commit_sha": wiki_version.get("commit_sha"),
        "root_sections": root_sections,
        "page_index": enriched_page_index,
        "source_index": list(source_index.values())[:120],
        "stats": {
            "section_count": len(root_sections),
            "page_count": len(page_index),
            "source_file_count": len(source_index),
        },
    }


def _source_references(state: AnalysisState) -> list[dict[str, str]]:
    references: list[dict[str, str]] = []
    guide = state.get("project_guide", {})
    stack = state.get("stack_report", {})
    architecture = state.get("architecture_report", {})
    dependency_graph = state.get("dependency_graph", {})
    symbol_index = state.get("symbol_index", {})

    for path in stack.get("entrypoints") or []:
        _append_reference(references, path, "entrypoint", "项目入口文件")
    for path in guide.get("recommended_reading") or []:
        _append_reference(references, path, "recommended", "推荐阅读路径")
    for component in architecture.get("components") or []:
        for path in component.get("files") or []:
            _append_reference(references, path, "component", f"组件：{component.get('name', '未知')}")
    for hotspot in dependency_graph.get("hotspots") or []:
        path = hotspot.get("file_path")
        if path:
            _append_reference(references, path, "hotspot", f"依赖热点，出边 {hotspot.get('outgoing_edges', 0)}")
    for route in symbol_index.get("api_surface") or []:
        path = route.get("file_path")
        if path:
            method = route.get("method") or "ANY"
            route_path = route.get("path") or "未知路由"
            _append_reference(references, path, "api", f"接口线索：{method} {route_path}")

    return references[:40]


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


def _page_importance(slug: str) -> str:
    if slug in {"overview", "project-document", "architecture", "core-modules", "core-flows"}:
        return "high"
    if slug in {"quick-start", "api", "data-model", "dependencies", "reading-path"}:
        return "medium"
    return "low"


def _related_pages(slug: str, section_pages: list[str], index: int) -> list[str]:
    related = []
    if index > 0:
        related.append(section_pages[index - 1])
    if index + 1 < len(section_pages):
        related.append(section_pages[index + 1])
    cross_links = {
        "overview": ["architecture", "reading-path"],
        "project-document": ["overview", "extension-guide"],
        "architecture": ["core-flows", "dependencies"],
        "core-modules": ["api", "data-model"],
        "core-flows": ["api", "architecture"],
        "quality": ["security", "extension-guide"],
        "security": ["quality", "config-deploy"],
    }
    for item in cross_links.get(slug, []):
        if item != slug and item not in related:
            related.append(item)
    return related[:4]


def _append_reference(references: list[dict[str, str]], path: Any, kind: str, reason: str) -> None:
    if not path:
        return
    normalized = str(path)
    for reference in references:
        if reference["path"] == normalized and reference["kind"] == kind:
            return
    references.append({"path": normalized, "kind": kind, "reason": reason})


def _suggested_questions(state: AnalysisState, wiki_version: dict[str, Any]) -> list[dict[str, str]]:
    questions: list[dict[str, str]] = []
    architecture = state.get("architecture_report", {})
    for question in architecture.get("deep_dive_questions") or []:
        _append_question(questions, str(question), "架构追问", "architecture_report")

    defaults = [
        ("这个项目从哪里开始读最有效？", "阅读路径", "understanding_report"),
        ("核心业务流程从入口到数据层是怎么走的？", "核心流程", "architecture_report"),
        ("哪些文件最值得优先重构或补测试？", "质量治理", "insight_report"),
        ("这个仓库目前有哪些安全风险或敏感信息风险？", "安全", "security_report"),
        ("如果我要新增一个功能，应该改哪些模块？", "扩展开发", "wiki_plan"),
    ]
    page_titles = {page.get("title") for page in wiki_version.get("pages") or []}
    for prompt, category, source in defaults:
        if category in page_titles or source != "wiki_plan":
            _append_question(questions, prompt, category, source)
    return questions[:10]


def _append_question(questions: list[dict[str, str]], prompt: str, category: str, source: str) -> None:
    if not prompt or any(question["prompt"] == prompt for question in questions):
        return
    questions.append({"prompt": prompt, "category": category, "source": source})


def _limitations(
    state: AnalysisState,
    context_coverage: int,
    skipped: list[dict[str, Any]],
) -> list[str]:
    limitations = ["未执行仓库代码，运行时分支和外部服务契约需要人工确认。"]
    if context_coverage < 30:
        limitations.append("AI 上下文只覆盖了部分优先文件，大仓库需要继续分批索引。")
    if skipped:
        limitations.append("部分文件因体积、二进制或忽略规则未纳入扫描。")
    if not state.get("ai_config"):
        limitations.append("未配置 AI 时，项目说明和 Wiki 使用规则兜底生成。")
    return limitations


def _confidence(artifact_names: list[str], body: Any) -> str:
    body_text = str(body or "")
    if len(artifact_names) >= 2 and "暂未识别" not in body_text[:800]:
        return "high"
    if artifact_names:
        return "medium"
    return "low"


def _reason_counts(skipped: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in skipped:
        reason = str(item.get("reason") or "unknown")
        counts[reason] = counts.get(reason, 0) + 1
    return counts


def _percent(part: int, total: int) -> int:
    if total <= 0:
        return 0
    return min(100, max(0, round(part / total * 100)))
