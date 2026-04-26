from __future__ import annotations


def infer_architecture(
    inventory: dict,
    stack_report: dict,
    dependency_graph: dict,
    quality_report: dict,
    security_report: dict,
) -> dict:
    modules = dependency_graph.get("module_counts", [])
    frameworks = set(stack_report.get("frameworks", []))
    files = inventory.get("files", [])
    components = _components_from_stack(frameworks, modules, files)
    risks = _risks_from_reports(quality_report, security_report)
    layers = _layers_from_files(files, components)
    data_flow = _data_flow(components, frameworks)

    return {
        "style": _architecture_style(frameworks, modules),
        "components": components,
        "layers": layers,
        "module_map": modules[:30],
        "data_flow": data_flow,
        "diagram": _diagram_from_components(components, data_flow),
        "analysis_passes": _analysis_passes(inventory, stack_report, dependency_graph, components),
        "dependency_overview": {
            "hotspots": dependency_graph.get("hotspots", [])[:12],
            "internal_edges": dependency_graph.get("internal_edges", [])[:30],
            "external_dependencies": dependency_graph.get("external_dependencies", [])[:30],
        },
        "risk_summary": risks,
        "extension_points": [
            {
                "name": "security_scanners",
                "description": "可接入 Semgrep、Bandit、OSV、Trivy、CodeQL 等扫描器。",
            },
            {
                "name": "quality_analyzers",
                "description": "可接入 ESLint、Ruff、mypy、coverage 和复杂度分析。",
            },
            {
                "name": "architecture_rules",
                "description": "可增加模块边界、依赖方向和 API 契约规则。",
            },
        ],
        "reading_strategy": _reading_strategy(stack_report, components, dependency_graph),
        "deep_dive_questions": _deep_dive_questions(components, dependency_graph, risks),
        "summary": {
            "module_count": len(modules),
            "component_count": len(components),
            "layer_count": len(layers),
            "flow_count": len(data_flow),
            "primary_languages": inventory.get("languages", {}),
        },
    }


def _architecture_style(frameworks: set[str], modules: list[dict]) -> str:
    if {"Next.js", "FastAPI"} <= frameworks:
        return "fullstack-web-platform"
    if "Next.js" in frameworks or "React" in frameworks:
        return "frontend-web-app"
    if "FastAPI" in frameworks or "Django" in frameworks or "Flask" in frameworks:
        return "backend-api-service"
    if len(modules) > 8:
        return "modular-application"
    return "single-repository-application"


def _components_from_stack(
    frameworks: set[str],
    modules: list[dict],
    files: list[dict],
) -> list[dict]:
    components: list[dict] = []
    if "Next.js" in frameworks or "React" in frameworks:
        components.append(
            {
                "name": "web",
                "kind": "frontend",
                "description": "负责用户界面、路由、状态展示和交互。",
                "files": _first_matching_paths(files, ["app/", "pages/", "components/", "apps/web/"]),
                "signals": _signals(["Next.js" if "Next.js" in frameworks else None, "React" if "React" in frameworks else None]),
                "importance": "high",
            }
        )
    if "FastAPI" in frameworks or "Django" in frameworks or "Flask" in frameworks:
        components.append(
            {
                "name": "api",
                "kind": "backend",
                "description": "负责业务 API、鉴权、数据访问和外部服务编排。",
                "files": _first_matching_paths(files, ["app/routers/", "routers/", "api/", "services/api/"]),
                "signals": _signals([framework for framework in ["FastAPI", "Django", "Flask"] if framework in frameworks]),
                "importance": "high",
            }
        )
    if "Celery" in frameworks or any(module["name"] in {"worker", "workers", "jobs"} for module in modules):
        components.append(
            {
                "name": "worker",
                "kind": "background-worker",
                "description": "负责后台任务、长耗时分析和异步处理。",
                "files": _first_matching_paths(files, ["worker", "workers", "jobs", "tasks"]),
                "signals": _signals(["Celery" if "Celery" in frameworks else "worker module"]),
                "importance": "medium",
            }
        )
    if "LangGraph" in frameworks or "LangChain" in frameworks:
        components.append(
            {
                "name": "ai-analysis-engine",
                "kind": "ai-workflow",
                "description": "负责多阶段 AI 分析、摘要、索引和问答上下文生成。",
                "files": _first_matching_paths(files, ["analysis/", "ai/", "langgraph", "langchain"]),
                "signals": _signals([framework for framework in ["LangGraph", "LangChain"] if framework in frameworks]),
                "importance": "high",
            }
        )
    data_files = _first_matching_paths(files, ["models", "schemas", "db/", "database", "migrations"])
    if data_files:
        components.append(
            {
                "name": "data-model",
                "kind": "data",
                "description": "负责数据模型、schema、数据库连接或持久化结构。",
                "files": data_files,
                "signals": ["model/schema files"],
                "importance": "medium",
            }
        )
    if not components:
        for module in modules[:5]:
            components.append(
                {
                    "name": module["name"],
                    "kind": "module",
                    "description": f"{module['name']} 模块包含 {module['file_count']} 个文件。",
                    "files": _first_matching_paths(files, [f"{module['name']}/", module["name"]]),
                    "signals": [f"{module.get('file_count', 0)} files"],
                    "importance": "medium",
                }
            )
    return components


def _data_flow(components: list[dict], frameworks: set[str]) -> list[dict]:
    names = {component["name"] for component in components}
    flows = []
    if {"web", "api"} <= names:
        flows.append(
            {
                "from": "web",
                "to": "api",
                "description": "前端通过 HTTP API 读写项目和分析数据。",
                "confidence": "high",
                "evidence": ["frontend framework", "backend framework"],
            }
        )
    if {"api", "data-model"} <= names:
        flows.append(
            {
                "from": "api",
                "to": "data-model",
                "description": "API 层通过模型、schema 或数据库连接完成数据读写。",
                "confidence": "medium",
                "evidence": ["model/schema files"],
            }
        )
    if {"api", "worker"} <= names:
        flows.append(
            {
                "from": "api",
                "to": "worker",
                "description": "API 创建任务，后台 Worker 执行长耗时处理。",
                "confidence": "medium",
                "evidence": ["worker/task files"],
            }
        )
    if {"worker", "ai-analysis-engine"} <= names:
        flows.append(
            {
                "from": "worker",
                "to": "ai-analysis-engine",
                "description": "Worker 驱动 AI 分析图生成产物。",
                "confidence": "high" if {"LangGraph", "LangChain"} & frameworks else "medium",
                "evidence": ["AI workflow framework"],
            }
        )
    if not flows and len(components) > 1:
        flows.append(
            {
                "from": components[0]["name"],
                "to": components[1]["name"],
                "description": "模块间关系需要结合代码进一步确认。",
                "confidence": "low",
                "evidence": ["module order"],
            }
        )
    return flows


def _risks_from_reports(quality_report: dict, security_report: dict) -> list[dict]:
    risks = []
    for issue in quality_report.get("issues", [])[:5]:
        risks.append({"kind": "quality", **issue})
    for finding in security_report.get("findings", [])[:5]:
        risks.append({"kind": "security", **finding})
    return risks


def _layers_from_files(files: list[dict], components: list[dict]) -> list[dict]:
    layer_specs = [
        ("presentation", "交互与页面层", ["app/", "pages/", "components/", "templates/", "views/"]),
        ("api", "接口与控制层", ["routers/", "controllers/", "api/", "routes/"]),
        ("application", "业务编排层", ["services/", "use_cases/", "handlers/", "analysis/"]),
        ("domain-data", "领域与数据层", ["models", "schemas", "entities", "repositories/", "db/", "database"]),
        ("infrastructure", "基础设施与自动化", ["worker", "tasks", "jobs", "config", "docker", ".github/"]),
    ]
    layers = []
    for key, title, patterns in layer_specs:
        paths = _first_matching_paths(files, patterns, limit=10)
        related_components = [
            component["name"]
            for component in components
            if any(path in set(component.get("files", [])) for path in paths)
        ]
        if paths or related_components:
            layers.append(
                {
                    "key": key,
                    "title": title,
                    "description": _layer_description(key),
                    "files": paths,
                    "components": related_components,
                }
            )
    return layers


def _diagram_from_components(components: list[dict], data_flow: list[dict]) -> dict:
    return {
        "nodes": [
            {
                "id": component["name"],
                "label": component["name"],
                "kind": component.get("kind", "component"),
                "importance": component.get("importance", "medium"),
            }
            for component in components
        ],
        "edges": [
            {
                "source": flow.get("from"),
                "target": flow.get("to"),
                "label": flow.get("description"),
                "confidence": flow.get("confidence", "medium"),
            }
            for flow in data_flow
        ],
    }


def _analysis_passes(
    inventory: dict,
    stack_report: dict,
    dependency_graph: dict,
    components: list[dict],
) -> list[dict]:
    return [
        {
            "name": "structure_scan",
            "title": "结构扫描",
            "result": f"{inventory.get('total_files', 0)} 个文件，{len(inventory.get('languages', {}))} 种语言。",
        },
        {
            "name": "stack_detection",
            "title": "技术栈识别",
            "result": f"{len(stack_report.get('frameworks', []))} 个框架，{len(stack_report.get('entrypoints', []))} 个入口。",
        },
        {
            "name": "dependency_mapping",
            "title": "依赖映射",
            "result": (
                f"{dependency_graph.get('summary', {}).get('internal_edge_count', 0)} 条内部边，"
                f"{dependency_graph.get('summary', {}).get('external_dependency_count', 0)} 个外部依赖。"
            ),
        },
        {
            "name": "component_synthesis",
            "title": "组件综合",
            "result": f"{len(components)} 个候选组件，已绑定代表性证据文件。",
        },
    ]


def _reading_strategy(
    stack_report: dict,
    components: list[dict],
    dependency_graph: dict,
) -> list[dict]:
    return [
        {
            "step": "入口",
            "focus": "先确认项目如何启动、请求从哪里进入。",
            "files": stack_report.get("entrypoints", [])[:8],
        },
        {
            "step": "组件",
            "focus": "按 web/api/worker/data-model 等组件逐个阅读代表性文件。",
            "files": [path for component in components for path in component.get("files", [])][:12],
        },
        {
            "step": "依赖热点",
            "focus": "最后检查 import 出边多的文件，理解核心耦合点。",
            "files": [
                item.get("file_path")
                for item in dependency_graph.get("hotspots", [])[:8]
                if item.get("file_path")
            ],
        },
    ]


def _deep_dive_questions(
    components: list[dict],
    dependency_graph: dict,
    risks: list[dict],
) -> list[str]:
    questions = [
        "一个外部请求从入口到数据层会经过哪些文件？",
        "哪些模块承担业务编排，哪些模块只是 UI 或数据结构？",
        "新增功能时应该优先改哪个组件，哪些地方需要同步测试？",
    ]
    if dependency_graph.get("hotspots"):
        questions.append("依赖热点文件为什么出边多，是否存在职责过重或模块边界模糊？")
    if risks:
        questions.append("当前最高优先级风险对应哪些文件，修复会影响哪些模块？")
    if any(component.get("kind") == "ai-workflow" for component in components):
        questions.append("AI/自动化流程的状态输入输出是什么，失败重试和证据来源在哪里？")
    return questions


def _first_matching_paths(files: list[dict], patterns: list[str], limit: int = 8) -> list[str]:
    paths: list[str] = []
    lower_patterns = [pattern.lower() for pattern in patterns if pattern]
    for file in files:
        path = file.get("path", "")
        lower_path = path.lower()
        if any(pattern in lower_path for pattern in lower_patterns):
            paths.append(path)
        if len(paths) >= limit:
            break
    return paths


def _signals(values: list[object]) -> list[str]:
    return [str(value) for value in values if value]


def _layer_description(key: str) -> str:
    descriptions = {
        "presentation": "承载用户界面、页面路由和交互状态。",
        "api": "承载外部接口、请求解析、鉴权和控制器入口。",
        "application": "承载业务编排、任务流程和应用服务。",
        "domain-data": "承载领域对象、数据模型、schema 和持久化边界。",
        "infrastructure": "承载后台任务、部署、配置和工程自动化。",
    }
    return descriptions.get(key, "从仓库目录结构推断出的分层。")
