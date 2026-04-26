from __future__ import annotations

from typing import Any, Optional

from app.analysis.registries import WikiPageTemplate, artifact_metadata, list_wiki_page_templates
from app.analysis.state import AnalysisState


def build_wiki_version(state: AnalysisState) -> dict[str, Any]:
    pages = [_build_page(template.page_type, state) for template in list_wiki_page_templates()]
    pages = [page for page in pages if page is not None]
    pages = [_enrich_page_sources(page, state) for page in pages]
    return {
        "repository": f"{state['repository_owner']}/{state['repository_name']}",
        "commit_sha": state.get("commit_sha"),
        "schema_version": "1.0",
        "generator": "repo_wiki_v1",
        "nav": [
            {
                "page_type": page["page_type"],
                "slug": page["slug"],
                "title": page["title"],
                "order": page["order"],
            }
            for page in pages
        ],
        "source_artifacts": artifact_metadata(
            [
                "project_document",
                "understanding_report",
                "project_guide",
                "file_inventory",
                "stack_report",
                "architecture_report",
                "dependency_graph",
                "api_surface",
                "symbol_index",
                "quality_report",
                "security_report",
                "insight_report",
            ]
        ),
        "pages": pages,
    }


def _build_page(page_type: str, state: AnalysisState) -> Optional[dict[str, Any]]:
    builders = {
        "overview": _overview_page,
        "project_document": _project_document_page,
        "quick_start": _quick_start_page,
        "directory_structure": _directory_structure_page,
        "architecture": _architecture_page,
        "core_modules": _core_modules_page,
        "core_flows": _core_flows_page,
        "api": _api_page,
        "data_model": _data_model_page,
        "dependencies": _dependencies_page,
        "config_deploy": _config_deploy_page,
        "ai_analysis": _ai_analysis_page,
        "quality": _quality_page,
        "security": _security_page,
        "extension_guide": _extension_guide_page,
        "reading_path": _reading_path_page,
        "update_history": _update_history_page,
    }
    builder = builders.get(page_type)
    if builder:
        return builder(state)
    template = _template_for(page_type)
    return _generic_page(template, state) if template else None


def _overview_page(state: AnalysisState) -> dict[str, Any]:
    guide = state.get("project_guide", {})
    stack = state.get("stack_report", {})
    inventory = state.get("inventory", {})
    languages = _format_mapping(guide.get("languages") or inventory.get("languages") or {})
    frameworks = _format_list(guide.get("frameworks") or stack.get("frameworks") or [])
    entrypoints = _format_list(guide.get("entrypoints") or stack.get("entrypoints") or [])
    reading = _format_list(guide.get("recommended_reading") or [])
    summary = guide.get("summary") or "系统已整理仓库证据，但尚未生成 AI 摘要。"

    body = "\n\n".join(
        [
            "# 项目总览",
            summary,
            "## 核心画像",
            f"- 主要语言：{languages}",
            f"- 主要框架：{frameworks}",
            f"- 入口文件：{entrypoints}",
            f"- 当前 Commit：`{state.get('commit_sha') or '未知'}`",
            "## 建议先读",
            _bullet_list(guide.get("recommended_reading") or [], empty="暂未识别推荐阅读文件。"),
            "## 证据来源",
            "- `project_guide`\n- `stack_report`\n- `file_inventory`",
        ]
    )
    return _page(
        page_type="overview",
        slug="overview",
        title="项目总览",
        order=10,
        summary=summary,
        body=body,
        source_artifacts=["project_guide", "stack_report", "file_inventory"],
        keywords=[languages, frameworks, entrypoints, reading],
    )


def _architecture_page(state: AnalysisState) -> dict[str, Any]:
    architecture = state.get("architecture_report", {})
    dependency_graph = state.get("dependency_graph", {})
    components = architecture.get("components") or []
    layers = architecture.get("layers") or []
    data_flow = architecture.get("data_flow") or []
    risks = architecture.get("risk_summary") or []
    extension_points = architecture.get("extension_points") or []
    questions = architecture.get("deep_dive_questions") or []
    passes = architecture.get("analysis_passes") or []
    summary = (
        f"系统风格：{architecture.get('style') or '未知'}；"
        f"识别到 {len(components)} 个组件、"
        f"{len(layers)} 个候选分层、"
        f"{dependency_graph.get('summary', {}).get('internal_edge_count', 0)} 条内部依赖边。"
    )
    body = "\n\n".join(
        [
            "# 架构与数据流",
            summary,
            "## 分析过程",
            _pass_list(passes),
            "## 架构图谱",
            _diagram_text(architecture.get("diagram") or {}),
            "## 分层视角",
            _layer_list(layers),
            "## 组件",
            _component_list(components),
            "## 数据流",
            _flow_list(data_flow),
            "## 架构风险",
            _issue_list(risks),
            "## 扩展点",
            _record_list(extension_points, "name", "description"),
            "## 值得继续追问的问题",
            _bullet_list(questions, empty="暂无进一步追问建议。"),
            "## 证据来源",
            "- `architecture_report`\n- `dependency_graph`",
        ]
    )
    return _page(
        page_type="architecture",
        slug="architecture",
        title="架构与数据流",
        order=20,
        summary=summary,
        body=body,
        source_artifacts=["architecture_report", "dependency_graph"],
        keywords=[architecture.get("style"), _format_list([item.get("name") for item in components])],
    )


def _project_document_page(state: AnalysisState) -> dict[str, Any]:
    guide = state.get("project_guide", {})
    summary = guide.get("summary") or "项目说明文档将在 AI 生成后进一步完善。"
    body = "\n\n".join(
        [
            "# 项目说明",
            summary,
            "## 页面目标",
            "把仓库目的、技术栈、架构、核心流程、风险和扩展建议收敛到一篇可连续阅读的说明文档。",
            "## 当前可确认的信息",
            f"- 仓库：`{state['repository_owner']}/{state['repository_name']}`",
            f"- 当前 Commit：`{state.get('commit_sha') or '未知'}`",
            f"- 推荐阅读：{_format_list(guide.get('recommended_reading') or [])}",
            "## 不确定点",
            "AI 生成前，复杂业务语义只能基于文件、符号、依赖和配置证据推断。",
            "## 证据来源",
            "- `project_document`\n- `project_guide`",
        ]
    )
    return _page(
        page_type="project_document",
        slug="project-document",
        title="项目说明",
        order=15,
        summary=summary,
        body=body,
        source_artifacts=["project_document", "project_guide"],
        keywords=[summary],
    )


def _quick_start_page(state: AnalysisState) -> dict[str, Any]:
    stack = state.get("stack_report", {})
    commands = stack.get("commands") or {}
    entrypoints = stack.get("entrypoints") or []
    package_managers = stack.get("package_managers") or []
    config_files = stack.get("config_files") or []
    summary = "根据配置文件、入口文件和包管理器线索整理首次运行路径。"
    body = "\n\n".join(
        [
            "# 快速开始",
            summary,
            "## 包管理器",
            _bullet_list(package_managers, empty="暂未识别包管理器。"),
            "## 入口文件",
            _bullet_list(entrypoints, empty="暂未识别入口文件。"),
            "## 可能的命令",
            _command_list(commands),
            "## 相关配置",
            _bullet_list(config_files[:12], empty="暂未识别配置文件。"),
            "## 新人阅读建议",
            "先看包管理器与入口文件，再检查 README、环境变量样例和部署配置。",
            "## 证据来源",
            "- `stack_report`",
        ]
    )
    return _page(
        page_type="quick_start",
        slug="quick-start",
        title="快速开始",
        order=20,
        summary=summary,
        body=body,
        source_artifacts=["stack_report"],
        keywords=[_format_mapping(commands), _format_list(entrypoints)],
    )


def _directory_structure_page(state: AnalysisState) -> dict[str, Any]:
    inventory = state.get("inventory", {})
    dependency_graph = state.get("dependency_graph", {})
    modules = dependency_graph.get("module_counts") or []
    summary = (
        f"当前仓库纳入分析 {inventory.get('total_files', 0)} 个文件，"
        f"主要语言为 {_format_mapping(inventory.get('languages') or {})}。"
    )
    body = "\n\n".join(
        [
            "# 目录结构",
            summary,
            "## 顶层目录",
            _record_list(modules[:12], "name", "file_count", label="文件数"),
            "## 语言分布",
            _mapping_list(inventory.get("languages") or {}),
            "## 代表性文件",
            _bullet_list([file.get("path") for file in (inventory.get("files") or [])[:20]], empty="暂未识别文件。"),
            "## 跳过的文件",
            _record_list(inventory.get("skipped", [])[:8], "path", "reason", label="原因"),
            "## 证据来源",
            "- `file_inventory`\n- `dependency_graph`",
        ]
    )
    return _page(
        page_type="directory_structure",
        slug="directory-structure",
        title="目录结构",
        order=30,
        summary=summary,
        body=body,
        source_artifacts=["file_inventory", "dependency_graph"],
        keywords=[_format_mapping(inventory.get("languages") or {})],
    )


def _api_page(state: AnalysisState) -> dict[str, Any]:
    symbol_index = state.get("symbol_index", {})
    routes = symbol_index.get("api_surface") or []
    summary = f"从仓库证据中识别到 {len(routes)} 个 API 或路由线索。"
    body = "\n\n".join(
        [
            "# 接口与路由",
            summary,
            "## 路由列表",
            _route_list(routes),
            "## 证据来源",
            "- `api_surface`\n- `symbol_index`",
        ]
    )
    return _page(
        page_type="api",
        slug="api",
        title="接口与路由",
        order=40,
        summary=summary,
        body=body,
        source_artifacts=["api_surface", "symbol_index"],
        keywords=[_format_list([route.get("path") for route in routes])],
    )


def _core_modules_page(state: AnalysisState) -> dict[str, Any]:
    symbol_index = state.get("symbol_index", {})
    dependency_graph = state.get("dependency_graph", {})
    architecture = state.get("architecture_report", {})
    modules = symbol_index.get("modules") or []
    hotspots = dependency_graph.get("hotspots") or []
    components = architecture.get("components") or []
    summary = f"识别到 {len(modules)} 个符号模块和 {len(hotspots)} 个依赖热点。"
    body = "\n\n".join(
        [
            "# 核心模块",
            summary,
            "## 组件级阅读入口",
            _component_entry_list(components),
            "## 符号密集模块",
            _record_list(modules[:12], "name", "symbol_count", label="符号数"),
            "## 依赖热点文件",
            _record_list(hotspots[:12], "file_path", "outgoing_edges", label="出边"),
            "## 新人阅读建议",
            "优先阅读符号密集模块，再查看依赖热点文件中的 import 和调用关系。",
            "## 证据来源",
            "- `symbol_index`\n- `dependency_graph`",
        ]
    )
    return _page(
        page_type="core_modules",
        slug="core-modules",
        title="核心模块",
        order=50,
        summary=summary,
        body=body,
        source_artifacts=["symbol_index", "dependency_graph"],
        keywords=[_format_list([module.get("name") for module in modules])],
    )


def _core_flows_page(state: AnalysisState) -> dict[str, Any]:
    architecture = state.get("architecture_report", {})
    routes = (state.get("symbol_index") or {}).get("api_surface") or []
    flows = architecture.get("data_flow") or []
    reading_strategy = architecture.get("reading_strategy") or []
    summary = f"识别到 {len(flows)} 条架构数据流和 {len(routes)} 个接口入口线索。"
    body = "\n\n".join(
        [
            "# 核心流程",
            summary,
            "## 端到端链路",
            _flow_list(flows),
            "## 可能的外部入口",
            _route_list(routes[:20]),
            "## 追代码路线",
            _reading_strategy_list(reading_strategy),
            "## 新人阅读建议",
            "从入口路由或启动文件开始，沿数据流追到服务、持久化和外部依赖。",
            "## 不确定点",
            "未执行仓库代码，因此运行时分支、动态路由和外部服务契约需要人工确认。",
            "## 证据来源",
            "- `architecture_report`\n- `api_surface`\n- `symbol_index`",
        ]
    )
    return _page(
        page_type="core_flows",
        slug="core-flows",
        title="核心流程",
        order=60,
        summary=summary,
        body=body,
        source_artifacts=["architecture_report", "api_surface", "symbol_index"],
        keywords=[_format_list([route.get("path") for route in routes])],
    )


def _data_model_page(state: AnalysisState) -> dict[str, Any]:
    symbols = (state.get("symbol_index") or {}).get("symbols") or []
    inventory = state.get("inventory", {})
    model_symbols = [
        symbol
        for symbol in symbols
        if symbol.get("kind") == "class"
        and any(marker in symbol.get("name", "").lower() for marker in ["model", "schema", "entity", "dto"])
    ]
    data_files = [
        file["path"]
        for file in inventory.get("files", [])
        if file["path"].endswith((".sql", "schema.prisma", "models.py", "schemas.py"))
        or "model" in file["path"].lower()
        or "schema" in file["path"].lower()
    ]
    summary = f"识别到 {len(model_symbols)} 个疑似数据模型符号和 {len(data_files)} 个数据相关文件。"
    body = "\n\n".join(
        [
            "# 数据模型",
            summary,
            "## 疑似模型符号",
            _symbol_list(model_symbols[:30]),
            "## 数据相关文件",
            _bullet_list(data_files[:30], empty="暂未识别明确的数据模型或 schema 文件。"),
            "## 新人阅读建议",
            "优先确认模型文件、数据库迁移、请求/响应 schema，再回到接口和业务流程中看数据如何流动。",
            "## 证据来源",
            "- `symbol_index`\n- `file_inventory`",
        ]
    )
    return _page(
        page_type="data_model",
        slug="data-model",
        title="数据模型",
        order=80,
        summary=summary,
        body=body,
        source_artifacts=["symbol_index", "file_inventory"],
        keywords=[_format_list([symbol.get("name") for symbol in model_symbols])],
    )


def _dependencies_page(state: AnalysisState) -> dict[str, Any]:
    graph = state.get("dependency_graph", {})
    dependencies = graph.get("external_dependencies") or []
    edges = graph.get("internal_edges") or []
    summary = (
        f"识别到 {len(dependencies)} 个外部依赖和 "
        f"{graph.get('summary', {}).get('internal_edge_count', len(edges))} 条内部依赖边。"
    )
    body = "\n\n".join(
        [
            "# 依赖关系",
            summary,
            "## 外部依赖",
            _dependency_list(dependencies[:40]),
            "## 内部依赖样例",
            _edge_list(edges[:30]),
            "## 依赖热点",
            _record_list(graph.get("hotspots", [])[:12], "file_path", "outgoing_edges", label="出边"),
            "## 证据来源",
            "- `dependency_graph`\n- `stack_report`",
        ]
    )
    return _page(
        page_type="dependencies",
        slug="dependencies",
        title="依赖关系",
        order=90,
        summary=summary,
        body=body,
        source_artifacts=["dependency_graph", "stack_report"],
        keywords=[_format_list([dependency.get("name") for dependency in dependencies[:20]])],
    )


def _config_deploy_page(state: AnalysisState) -> dict[str, Any]:
    stack = state.get("stack_report", {})
    config_files = stack.get("config_files") or []
    deploy_files = [
        file
        for file in config_files
        if any(marker in file.lower() for marker in ["docker", "compose", "deploy", "vercel", "railway", "fly"])
    ]
    summary = f"识别到 {len(config_files)} 个配置文件和 {len(deploy_files)} 个部署相关文件。"
    body = "\n\n".join(
        [
            "# 配置与部署",
            summary,
            "## 配置文件",
            _bullet_list(config_files[:30], empty="暂未识别配置文件。"),
            "## 部署线索",
            _bullet_list(deploy_files[:20], empty="暂未识别明确部署文件。"),
            "## 可能的命令",
            _command_list(stack.get("commands") or {}),
            "## 不确定点",
            "环境变量名称、外部服务和生产拓扑需要结合部署平台配置确认。",
            "## 证据来源",
            "- `stack_report`\n- `file_inventory`",
        ]
    )
    return _page(
        page_type="config_deploy",
        slug="config-deploy",
        title="配置与部署",
        order=100,
        summary=summary,
        body=body,
        source_artifacts=["stack_report", "file_inventory"],
        keywords=[_format_list(config_files[:20])],
    )


def _ai_analysis_page(state: AnalysisState) -> dict[str, Any]:
    stack = state.get("stack_report", {})
    symbols = (state.get("symbol_index") or {}).get("symbols") or []
    ai_frameworks = [
        framework
        for framework in stack.get("frameworks", [])
        if framework.lower() in {"langchain", "langgraph", "openai", "celery"}
    ]
    ai_symbols = [
        symbol
        for symbol in symbols
        if any(marker in symbol.get("name", "").lower() for marker in ["ai", "agent", "llm", "embed", "analy"])
    ]
    summary = f"识别到 {len(ai_frameworks)} 个 AI/自动化框架线索和 {len(ai_symbols)} 个相关符号。"
    body = "\n\n".join(
        [
            "# AI 与自动化线索",
            summary,
            "## 框架线索",
            _bullet_list(ai_frameworks, empty="暂未识别明确 AI 框架。"),
            "## 相关符号",
            _symbol_list(ai_symbols[:30]),
            "## 新人阅读建议",
            "如果仓库包含 AI、队列、索引或自动化流程，优先阅读入口任务、配置和调用外部模型的位置。",
            "## 证据来源",
            "- `stack_report`\n- `symbol_index`\n- `dependency_graph`",
        ]
    )
    return _page(
        page_type="ai_analysis",
        slug="ai-analysis",
        title="AI 与自动化线索",
        order=110,
        summary=summary,
        body=body,
        source_artifacts=["stack_report", "symbol_index", "dependency_graph"],
        keywords=[_format_list(ai_frameworks), _format_list([symbol.get("name") for symbol in ai_symbols])],
    )


def _quality_page(state: AnalysisState) -> dict[str, Any]:
    quality = state.get("quality_report", {})
    insights = state.get("insight_report", {})
    issues = quality.get("issues") or []
    quality_findings = [
        finding
        for finding in insights.get("findings", [])
        if finding.get("source") in {"quality_report", "architecture_report", "dependency_graph"}
    ]
    summary = f"当前质量分：{quality.get('score', '未知')}；识别到 {len(issues)} 个基础质量问题。"
    body = "\n\n".join(
        [
            "# 代码质量",
            summary,
            "## 质量问题",
            _issue_list(issues),
            "## 治理优先级",
            _issue_list(quality_findings[:8]),
            "## 后续可扩展方向",
            "- 接入 Ruff、ESLint、Biome、mypy、pyright 等语言工具。\n"
            "- 增加圈复杂度、重复代码、测试覆盖率和架构边界规则。\n"
            "- 把规则包版本与 Wiki 版本绑定，便于追踪治理变化。",
            "## 证据来源",
            "- `quality_report`\n- `insight_report`",
        ]
    )
    return _page(
        page_type="quality",
        slug="quality",
        title="代码质量",
        order=50,
        summary=summary,
        body=body,
        source_artifacts=["quality_report", "insight_report"],
        keywords=[_format_list([issue.get("title") for issue in issues])],
    )


def _security_page(state: AnalysisState) -> dict[str, Any]:
    security = state.get("security_report", {})
    insights = state.get("insight_report", {})
    findings = security.get("findings") or []
    security_findings = [
        finding
        for finding in insights.get("findings", [])
        if finding.get("source") == "security_report"
    ]
    summary = f"基础安全扫描识别到 {len(findings)} 个提示。"
    body = "\n\n".join(
        [
            "# 安全风险",
            summary,
            "## 安全提示",
            _issue_list(findings),
            "## 高优先级风险",
            _issue_list(security_findings[:8]),
            "## 后续可扩展方向",
            "- 接入 Semgrep、Bandit、pip-audit、npm audit、OSV、Trivy 或 CodeQL。\n"
            "- 将每个扫描器作为插件注册，统一输出 finding schema。\n"
            "- 对公开仓库默认启用 secret scanning 和依赖漏洞提示。",
            "## 证据来源",
            "- `security_report`\n- `insight_report`",
        ]
    )
    return _page(
        page_type="security",
        slug="security",
        title="安全风险",
        order=60,
        summary=summary,
        body=body,
        source_artifacts=["security_report", "insight_report"],
        keywords=[_format_list([finding.get("title") for finding in findings])],
    )


def _extension_guide_page(state: AnalysisState) -> dict[str, Any]:
    architecture = state.get("architecture_report", {})
    extension_points = architecture.get("extension_points") or []
    insights = (state.get("insight_report") or {}).get("findings") or []
    summary = f"识别到 {len(extension_points)} 个扩展点和 {len(insights)} 个治理建议。"
    body = "\n\n".join(
        [
            "# 扩展开发指南",
            summary,
            "## 扩展点",
            _record_list(extension_points, "name", "description"),
            "## 先治理再扩展的风险",
            _issue_list(insights[:10]),
            "## 推荐开发顺序",
            "- 先确认入口、配置、数据模型和核心流程。\n"
            "- 新增能力时同步补充测试、配置样例和 Wiki 说明。\n"
            "- 后续扫描器应以独立插件输出统一 artifact schema。",
            "## 证据来源",
            "- `architecture_report`\n- `dependency_graph`\n- `insight_report`",
        ]
    )
    return _page(
        page_type="extension_guide",
        slug="extension-guide",
        title="扩展开发指南",
        order=140,
        summary=summary,
        body=body,
        source_artifacts=["architecture_report", "dependency_graph", "insight_report"],
        keywords=[_format_list([point.get("name") for point in extension_points])],
    )


def _reading_path_page(state: AnalysisState) -> dict[str, Any]:
    guide = state.get("project_guide", {})
    symbol_index = state.get("symbol_index", {})
    dependency_graph = state.get("dependency_graph", {})
    recommended = guide.get("recommended_reading") or []
    modules = symbol_index.get("modules") or []
    hotspots = dependency_graph.get("hotspots") or []
    summary = "为第一次阅读该仓库的人生成一条从入口到模块再到风险的路线。"
    body = "\n\n".join(
        [
            "# 阅读路径",
            summary,
            "## 第一站：入口与配置",
            _bullet_list(recommended[:8], empty="暂未识别推荐阅读文件。"),
            "## 第二站：核心模块",
            _record_list(modules[:8], "name", "symbol_count", label="符号数"),
            "## 第三站：依赖热点",
            _record_list(hotspots[:8], "file_path", "outgoing_edges", label="出边"),
            "## 阅读建议",
            "- 先读 README、配置和入口文件，确认项目目标和启动方式。\n"
            "- 再看符号最多的模块，理解业务核心。\n"
            "- 最后结合质量、安全和依赖热点决定后续治理优先级。",
            "## 证据来源",
            "- `project_guide`\n- `symbol_index`\n- `dependency_graph`",
        ]
    )
    return _page(
        page_type="reading_path",
        slug="reading-path",
        title="阅读路径",
        order=70,
        summary=summary,
        body=body,
        source_artifacts=["project_guide", "symbol_index", "dependency_graph"],
        keywords=[_format_list(recommended)],
    )


def _update_history_page(state: AnalysisState) -> dict[str, Any]:
    summary = f"当前 Wiki 对应 Commit：{state.get('commit_sha') or '未知'}。"
    body = "\n\n".join(
        [
            "# 更新记录",
            summary,
            "## 当前版本",
            f"- 仓库：`{state['repository_owner']}/{state['repository_name']}`",
            f"- Commit：`{state.get('commit_sha') or '未知'}`",
            f"- 默认分支：`{state.get('default_branch') or '未知'}`",
            "## 更新策略",
            "- 手动更新会重新拉取公开仓库并比较最新 commit。\n"
            "- 如果 commit 未变化且没有强制重建，后台任务会跳过重复分析。\n"
            "- 强制重建会基于当前 commit 重新生成文档、Wiki 和证据层。",
            "## 后续版本对比方向",
            "- 对比相邻 WikiVersion 的页面摘要、风险数量、依赖变化和核心模块变化。",
            "## 证据来源",
            "- `project_guide`\n- `file_inventory`",
        ]
    )
    return _page(
        page_type="update_history",
        slug="update-history",
        title="更新记录",
        order=160,
        summary=summary,
        body=body,
        source_artifacts=["project_guide", "file_inventory"],
        keywords=[state.get("commit_sha")],
    )


def _generic_page(template: WikiPageTemplate, state: AnalysisState) -> dict[str, Any]:
    summary = template.description
    body = "\n\n".join(
        [
            f"# {template.title}",
            summary,
            "## 页面目标",
            template.description,
            "## 关键结论",
            "当前页面等待 AI 基于仓库证据进一步展开。",
            "## 证据来源",
            "\n".join(f"- `{artifact}`" for artifact in template.required_artifacts),
            "## 不确定点",
            "暂未从仓库证据中确认更多细节。",
        ]
    )
    return _page(
        page_type=template.page_type,
        slug=template.slug,
        title=template.title,
        order=template.order,
        summary=summary,
        body=body,
        source_artifacts=list(template.required_artifacts),
        keywords=[state.get("repository_name")],
    )


def _template_for(page_type: str) -> Optional[WikiPageTemplate]:
    for template in list_wiki_page_templates():
        if template.page_type == page_type:
            return template
    return None


def _page(
    *,
    page_type: str,
    slug: str,
    title: str,
    order: int,
    summary: str,
    body: str,
    source_artifacts: list[str],
    keywords: list[Any],
) -> dict[str, Any]:
    return {
        "page_type": page_type,
        "slug": slug,
        "title": title,
        "order": order,
        "summary": summary,
        "body": body,
        "source_artifacts": artifact_metadata(source_artifacts),
        "keywords": [str(keyword) for keyword in keywords if keyword],
    }


def _enrich_page_sources(page: dict[str, Any], state: AnalysisState) -> dict[str, Any]:
    source_files = _source_files_for_page(page.get("page_type", ""), state)
    if not source_files:
        return page
    source_artifacts = [
        *page.get("source_artifacts", []),
        {
            "artifact_type": "source_files",
            "schema_version": "1.0",
            "title": "Relevant source files",
            "renderer": "source_file_list",
            "files": source_files,
        },
    ]
    return {
        **page,
        "body": _ensure_source_file_section(str(page.get("body") or ""), source_files),
        "source_artifacts": source_artifacts,
    }


def _source_files_for_page(page_type: str, state: AnalysisState) -> list[dict[str, str]]:
    inventory = state.get("inventory", {})
    stack = state.get("stack_report", {})
    guide = state.get("project_guide", {})
    architecture = state.get("architecture_report", {})
    dependency_graph = state.get("dependency_graph", {})
    symbol_index = state.get("symbol_index", {})
    quality = state.get("quality_report", {})
    security = state.get("security_report", {})
    insights = state.get("insight_report", {})

    recommended = _paths(guide.get("recommended_reading") or [], "recommended", "推荐阅读路径")
    entrypoints = _paths(stack.get("entrypoints") or [], "entrypoint", "项目入口")
    config_files = _paths(stack.get("config_files") or [], "config", "配置或部署线索")
    component_files = _component_paths(architecture.get("components") or [])
    layer_files = _layer_paths(architecture.get("layers") or [])
    reading_files = _reading_strategy_paths(architecture.get("reading_strategy") or [])
    route_files = _route_paths(symbol_index.get("api_surface") or [])
    symbol_files = _symbol_paths(symbol_index.get("symbols") or [])
    hotspot_files = _hotspot_paths(dependency_graph.get("hotspots") or [])
    dependency_files = _dependency_source_paths(dependency_graph.get("external_dependencies") or [])
    quality_files = _finding_paths(quality.get("issues") or [], "quality", "质量问题来源")
    security_files = _finding_paths(security.get("findings") or [], "security", "安全提示来源")
    insight_files = _finding_paths(insights.get("findings") or [], "insight", "治理洞察来源")
    inventory_files = _inventory_representative_paths(inventory)

    selectors: dict[str, list[dict[str, str]]] = {
        "overview": [*recommended, *entrypoints, *component_files, *inventory_files],
        "project_document": [*recommended, *entrypoints, *component_files, *route_files, *hotspot_files],
        "quick_start": [*entrypoints, *config_files, *recommended],
        "directory_structure": [*inventory_files, *recommended, *config_files],
        "architecture": [*component_files, *layer_files, *reading_files, *hotspot_files],
        "core_modules": [*component_files, *symbol_files, *hotspot_files],
        "core_flows": [*reading_files, *route_files, *component_files, *entrypoints],
        "api": [*route_files, *entrypoints],
        "data_model": [*_model_paths(symbol_index.get("symbols") or [], inventory), *symbol_files],
        "dependencies": [*dependency_files, *hotspot_files, *config_files],
        "config_deploy": [*config_files, *entrypoints],
        "ai_analysis": [*_ai_related_paths(symbol_index.get("symbols") or [], inventory), *config_files],
        "quality": [*quality_files, *insight_files, *hotspot_files],
        "security": [*security_files, *insight_files, *config_files],
        "extension_guide": [*component_files, *insight_files, *reading_files],
        "reading_path": [*recommended, *entrypoints, *hotspot_files, *component_files],
        "update_history": [*recommended, *config_files, *inventory_files],
    }
    selected = selectors.get(page_type, [*recommended, *entrypoints, *component_files])
    fallback = [*recommended, *entrypoints, *component_files, *route_files, *hotspot_files, *inventory_files]
    return _unique_sources([*selected, *fallback])[:8]


def _paths(paths: list[Any], kind: str, reason: str) -> list[dict[str, str]]:
    return [{"path": str(path), "kind": kind, "reason": reason} for path in paths if path]


def _component_paths(components: list[dict[str, Any]]) -> list[dict[str, str]]:
    sources: list[dict[str, str]] = []
    for component in components:
        name = component.get("name") or "组件"
        for path in component.get("files") or []:
            sources.append({"path": str(path), "kind": "component", "reason": f"{name} 的代表文件"})
    return sources


def _layer_paths(layers: list[dict[str, Any]]) -> list[dict[str, str]]:
    sources: list[dict[str, str]] = []
    for layer in layers:
        title = layer.get("title") or layer.get("key") or "分层"
        for path in layer.get("files") or []:
            sources.append({"path": str(path), "kind": "layer", "reason": f"{title} 分层证据"})
    return sources


def _reading_strategy_paths(items: list[dict[str, Any]]) -> list[dict[str, str]]:
    sources: list[dict[str, str]] = []
    for item in items:
        focus = item.get("focus") or item.get("step") or "阅读路线"
        for path in item.get("files") or []:
            sources.append({"path": str(path), "kind": "flow", "reason": str(focus)})
    return sources


def _route_paths(routes: list[dict[str, Any]]) -> list[dict[str, str]]:
    sources: list[dict[str, str]] = []
    for route in routes:
        path = route.get("file_path")
        if path:
            method = route.get("method") or "ANY"
            route_path = route.get("path") or "未知路由"
            sources.append({"path": str(path), "kind": "api", "reason": f"{method} {route_path}"})
    return sources


def _symbol_paths(symbols: list[dict[str, Any]]) -> list[dict[str, str]]:
    sources: list[dict[str, str]] = []
    for symbol in symbols:
        path = symbol.get("file_path")
        if path:
            name = symbol.get("name") or "symbol"
            kind = symbol.get("kind") or "symbol"
            sources.append({"path": str(path), "kind": kind, "reason": f"{kind}: {name}"})
    return sources


def _hotspot_paths(hotspots: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "path": str(item["file_path"]),
            "kind": "hotspot",
            "reason": f"依赖热点，出边 {item.get('outgoing_edges', 0)}",
        }
        for item in hotspots
        if item.get("file_path")
    ]


def _dependency_source_paths(dependencies: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "path": str(item["source"]),
            "kind": "dependency",
            "reason": f"{item.get('ecosystem', 'dependency')} 依赖声明",
        }
        for item in dependencies
        if item.get("source")
    ]


def _finding_paths(findings: list[dict[str, Any]], kind: str, reason: str) -> list[dict[str, str]]:
    return [
        {"path": str(item["file_path"]), "kind": kind, "reason": item.get("title") or reason}
        for item in findings
        if item.get("file_path")
    ]


def _inventory_representative_paths(inventory: dict[str, Any]) -> list[dict[str, str]]:
    markers = ("README", "package.json", "pyproject.toml", "requirements.txt", "go.mod", "pom.xml")
    sources = []
    for file in inventory.get("files") or []:
        path = str(file.get("path") or "")
        if path and ("/" not in path or path.endswith(markers) or any(marker in path for marker in markers)):
            sources.append({"path": path, "kind": "inventory", "reason": "仓库结构代表文件"})
    return sources[:16]


def _model_paths(symbols: list[dict[str, Any]], inventory: dict[str, Any]) -> list[dict[str, str]]:
    sources = [
        {"path": str(symbol["file_path"]), "kind": "model", "reason": f"疑似模型符号：{symbol.get('name')}"}
        for symbol in symbols
        if symbol.get("file_path")
        and symbol.get("kind") == "class"
        and any(marker in str(symbol.get("name", "")).lower() for marker in ["model", "schema", "entity", "dto"])
    ]
    for file in inventory.get("files") or []:
        path = str(file.get("path") or "")
        if path and any(marker in path.lower() for marker in ["model", "schema", "entity", "migration", ".sql"]):
            sources.append({"path": path, "kind": "model", "reason": "数据模型或 schema 文件"})
    return sources


def _ai_related_paths(symbols: list[dict[str, Any]], inventory: dict[str, Any]) -> list[dict[str, str]]:
    sources = [
        {"path": str(symbol["file_path"]), "kind": "ai", "reason": f"AI/自动化符号：{symbol.get('name')}"}
        for symbol in symbols
        if symbol.get("file_path")
        and any(marker in str(symbol.get("name", "")).lower() for marker in ["ai", "agent", "llm", "embed", "analy"])
    ]
    for file in inventory.get("files") or []:
        path = str(file.get("path") or "")
        if path and any(marker in path.lower() for marker in ["ai", "agent", "llm", "openai", "langchain", "langgraph"]):
            sources.append({"path": path, "kind": "ai", "reason": "AI/自动化相关文件"})
    return sources


def _unique_sources(sources: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for source in sources:
        path = source.get("path")
        if not path or path in seen:
            continue
        seen.add(path)
        unique.append(source)
    return unique


def _ensure_source_file_section(body: str, source_files: list[dict[str, str]]) -> str:
    if "Relevant source files" in body or "相关源码文件" in body:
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


def _format_mapping(mapping: dict[str, Any]) -> str:
    if not mapping:
        return "暂未识别"
    return "、".join(f"{key}:{value}" for key, value in mapping.items())


def _mapping_list(mapping: dict[str, Any]) -> str:
    if not mapping:
        return "暂未识别。"
    return "\n".join(f"- `{key}`：{value}" for key, value in mapping.items())


def _bullet_list(items: list[Any], *, empty: str) -> str:
    values = [str(item) for item in items if item]
    if not values:
        return empty
    return "\n".join(f"- `{value}`" for value in values)


def _record_list(
    items: list[dict[str, Any]],
    title_key: str,
    description_key: str,
    *,
    secondary: Optional[str] = None,
    label: Optional[str] = None,
) -> str:
    if not items:
        return "暂未识别。"
    lines = []
    for item in items:
        title = item.get(title_key) or "未知"
        description = item.get(description_key)
        if secondary and item.get(secondary):
            title = f"{title} · {item[secondary]}"
        if label:
            description = f"{label}: {description}"
        lines.append(f"- `{title}`：{description or '暂无描述'}")
    return "\n".join(lines)


def _flow_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂未识别。"
    return "\n".join(
        f"- `{item.get('from', '未知')}` -> `{item.get('to', '未知')}`："
        f"{item.get('description', '暂无描述')}"
        f"（可信度：{item.get('confidence', 'medium')}）"
        for item in items
    )


def _pass_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂未记录分析过程。"
    return "\n".join(
        f"- **{item.get('title', item.get('name', '分析步骤'))}**：{item.get('result', '暂无结果')}"
        for item in items
    )


def _diagram_text(diagram: dict[str, Any]) -> str:
    nodes = diagram.get("nodes") or []
    edges = diagram.get("edges") or []
    if not nodes and not edges:
        return "暂未生成架构图谱。"
    node_lines = [
        f"- 节点 `{node.get('label', node.get('id', '未知'))}`："
        f"{node.get('kind', 'component')} / {node.get('importance', 'medium')}"
        for node in nodes
    ]
    edge_lines = [
        f"- `{edge.get('source', '未知')}` -> `{edge.get('target', '未知')}`："
        f"{edge.get('label', '暂无说明')}"
        for edge in edges
    ]
    return "\n".join(["**节点**", *node_lines, "**关系**", *(edge_lines or ["- 暂未识别关系。"])])


def _layer_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂未识别清晰分层。"
    lines = []
    for item in items:
        files = item.get("files") or []
        file_text = "、".join(f"`{path}`" for path in files[:6]) if files else "暂无代表文件"
        lines.append(
            f"- **{item.get('title', item.get('key', '分层'))}**："
            f"{item.get('description', '暂无描述')} 代表文件：{file_text}"
        )
    return "\n".join(lines)


def _component_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂未识别。"
    lines = []
    for item in items:
        files = item.get("files") or []
        signals = item.get("signals") or []
        file_text = "、".join(f"`{path}`" for path in files[:6]) if files else "暂无代表文件"
        signal_text = f"；信号：{_format_list(signals)}" if signals else ""
        lines.append(
            f"- **{item.get('name', '未知')}** · `{item.get('kind', 'component')}`："
            f"{item.get('description', '暂无描述')} 代表文件：{file_text}{signal_text}"
        )
    return "\n".join(lines)


def _component_entry_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂未识别组件级入口。"
    lines = []
    for item in items[:12]:
        files = item.get("files") or []
        lines.append(
            f"- `{item.get('name', '未知')}`：{item.get('description', '暂无描述')} "
            f"建议看 {_format_list(files[:5])}"
        )
    return "\n".join(lines)


def _reading_strategy_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂未生成追代码路线。"
    lines = []
    for item in items:
        files = item.get("files") or []
        file_text = "、".join(f"`{path}`" for path in files[:8]) if files else "暂无文件"
        lines.append(f"- **{item.get('step', '步骤')}**：{item.get('focus', '暂无说明')} 文件：{file_text}")
    return "\n".join(lines)


def _issue_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂无明显问题。"
    lines = []
    for item in items:
        title = item.get("title") or "未命名问题"
        severity = item.get("severity") or "info"
        description = item.get("description") or "暂无描述"
        file_path = item.get("file_path")
        suffix = f" 来源：`{file_path}`" if file_path else ""
        lines.append(f"- **{severity}** `{title}`：{description}{suffix}")
    return "\n".join(lines)


def _command_list(commands: dict[str, Any]) -> str:
    if not commands:
        return "暂未从配置文件中识别明确命令。"
    lines = []
    for name, command in commands.items():
        if isinstance(command, list):
            command_value = " && ".join(str(part) for part in command)
        else:
            command_value = str(command)
        lines.append(f"- {name}: `{command_value}`")
    return "\n".join(lines)


def _route_list(routes: list[dict[str, Any]]) -> str:
    if not routes:
        return "暂未识别 API 路由。"
    lines = []
    for route in routes[:80]:
        method = route.get("method") or "ANY"
        path = route.get("path") or "未知路径"
        framework = route.get("framework") or "unknown"
        file_path = route.get("file_path") or "未知文件"
        line = route.get("line") or "?"
        handler = route.get("handler_hint")
        handler_text = f"；处理器：`{handler}`" if handler else ""
        lines.append(f"- `{method} {path}`：{framework}，来源 `{file_path}:{line}`{handler_text}")
    return "\n".join(lines)


def _symbol_list(symbols: list[dict[str, Any]]) -> str:
    if not symbols:
        return "暂未识别。"
    return "\n".join(
        f"- `{symbol.get('name', '未知')}`：{symbol.get('kind', 'symbol')}，"
        f"来源 `{symbol.get('file_path', '未知')}:{symbol.get('line', '?')}`"
        for symbol in symbols
    )


def _dependency_list(dependencies: list[dict[str, Any]]) -> str:
    if not dependencies:
        return "暂未识别外部依赖。"
    return "\n".join(
        f"- `{dependency.get('name', 'unknown')}`：{dependency.get('ecosystem', 'unknown')} "
        f"{dependency.get('version') or ''}，来源 `{dependency.get('source', 'unknown')}`"
        for dependency in dependencies
    )


def _edge_list(edges: list[dict[str, Any]]) -> str:
    if not edges:
        return "暂未识别内部依赖边。"
    return "\n".join(
        f"- `{edge.get('source', '未知')}` -> `{edge.get('target', '未知')}`："
        f"{edge.get('type', 'unknown')}"
        for edge in edges
    )
