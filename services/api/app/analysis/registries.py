from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ArtifactSchema:
    artifact_type: str
    title: str
    schema_version: str
    renderer: str
    retrieval_priority: int
    description: str


@dataclass(frozen=True)
class WikiPageTemplate:
    page_type: str
    slug: str
    title: str
    order: int
    required_artifacts: tuple[str, ...]
    description: str


ARTIFACT_SCHEMAS: dict[str, ArtifactSchema] = {
    "project_document": ArtifactSchema(
        artifact_type="project_document",
        title="项目说明文档",
        schema_version="1.0",
        renderer="markdown_document",
        retrieval_priority=110,
        description="AI 生成的完整项目说明文档。",
    ),
    "project_guide": ArtifactSchema(
        artifact_type="project_guide",
        title="项目指南",
        schema_version="1.0",
        renderer="project_guide",
        retrieval_priority=100,
        description="仓库用途、技术栈和推荐阅读路径的汇总。",
    ),
    "understanding_report": ArtifactSchema(
        artifact_type="understanding_report",
        title="理解报告",
        schema_version="1.0",
        renderer="understanding_report",
        retrieval_priority=98,
        description="索引覆盖、Wiki 生成计划、源码证据和推荐追问。",
    ),
    "insight_report": ArtifactSchema(
        artifact_type="insight_report",
        title="治理洞察",
        schema_version="1.0",
        renderer="finding_list",
        retrieval_priority=92,
        description="质量、安全、依赖和架构风险的聚合问题列表。",
    ),
    "architecture_report": ArtifactSchema(
        artifact_type="architecture_report",
        title="架构报告",
        schema_version="1.0",
        renderer="architecture",
        retrieval_priority=90,
        description="系统组件、数据流、架构风格和扩展点。",
    ),
    "api_surface": ArtifactSchema(
        artifact_type="api_surface",
        title="API 面",
        schema_version="1.0",
        renderer="api_surface",
        retrieval_priority=84,
        description="从仓库证据中识别到的 API 路由和处理器线索。",
    ),
    "symbol_index": ArtifactSchema(
        artifact_type="symbol_index",
        title="符号索引",
        schema_version="1.0",
        renderer="symbol_index",
        retrieval_priority=80,
        description="函数、类、组件、路由等代码符号索引。",
    ),
    "dependency_graph": ArtifactSchema(
        artifact_type="dependency_graph",
        title="依赖图",
        schema_version="1.0",
        renderer="dependency_graph",
        retrieval_priority=76,
        description="外部依赖、内部 import 关系和热点文件。",
    ),
    "stack_report": ArtifactSchema(
        artifact_type="stack_report",
        title="技术栈",
        schema_version="1.0",
        renderer="stack_report",
        retrieval_priority=72,
        description="语言、框架、入口文件、包管理器和启动命令。",
    ),
    "quality_report": ArtifactSchema(
        artifact_type="quality_report",
        title="代码质量",
        schema_version="1.0",
        renderer="quality_report",
        retrieval_priority=68,
        description="基础代码质量规则命中和质量评分。",
    ),
    "security_report": ArtifactSchema(
        artifact_type="security_report",
        title="安全提示",
        schema_version="1.0",
        renderer="security_report",
        retrieval_priority=68,
        description="基础安全风险、疑似敏感信息和危险模式。",
    ),
    "file_inventory": ArtifactSchema(
        artifact_type="file_inventory",
        title="文件清单",
        schema_version="1.0",
        renderer="json",
        retrieval_priority=50,
        description="仓库文件、语言分布和扫描边界。",
    ),
}


WIKI_PAGE_TEMPLATES: tuple[WikiPageTemplate, ...] = (
    WikiPageTemplate(
        page_type="overview",
        slug="overview",
        title="项目总览",
        order=10,
        required_artifacts=("project_guide", "stack_report", "file_inventory"),
        description="解释项目是什么、主要技术栈和第一阅读路径。",
    ),
    WikiPageTemplate(
        page_type="project_document",
        slug="project-document",
        title="项目说明",
        order=15,
        required_artifacts=("project_document", "project_guide"),
        description="沉淀完整项目说明文档的 Wiki 阅读入口。",
    ),
    WikiPageTemplate(
        page_type="quick_start",
        slug="quick-start",
        title="快速开始",
        order=20,
        required_artifacts=("stack_report", "project_guide"),
        description="解释首次运行、入口文件、包管理器和关键命令。",
    ),
    WikiPageTemplate(
        page_type="directory_structure",
        slug="directory-structure",
        title="目录结构",
        order=30,
        required_artifacts=("file_inventory", "stack_report"),
        description="解释主要目录、文件类型和仓库规模。",
    ),
    WikiPageTemplate(
        page_type="architecture",
        slug="architecture",
        title="架构与数据流",
        order=40,
        required_artifacts=("architecture_report", "dependency_graph"),
        description="描述系统组件、模块边界、数据流和架构风险。",
    ),
    WikiPageTemplate(
        page_type="core_modules",
        slug="core-modules",
        title="核心模块",
        order=50,
        required_artifacts=("symbol_index", "dependency_graph"),
        description="解释符号最多、依赖最密集或最值得优先阅读的模块。",
    ),
    WikiPageTemplate(
        page_type="core_flows",
        slug="core-flows",
        title="核心流程",
        order=60,
        required_artifacts=("architecture_report", "api_surface", "symbol_index"),
        description="解释从入口、接口、服务到数据或外部系统的关键链路。",
    ),
    WikiPageTemplate(
        page_type="api",
        slug="api",
        title="接口与路由",
        order=70,
        required_artifacts=("api_surface", "symbol_index"),
        description="列出 API 路由、处理器线索和来源文件。",
    ),
    WikiPageTemplate(
        page_type="data_model",
        slug="data-model",
        title="数据模型",
        order=80,
        required_artifacts=("symbol_index", "file_inventory"),
        description="解释仓库中疑似模型、实体、schema 和数据库文件。",
    ),
    WikiPageTemplate(
        page_type="dependencies",
        slug="dependencies",
        title="依赖关系",
        order=90,
        required_artifacts=("dependency_graph", "stack_report"),
        description="解释外部依赖、内部 import、热点文件和模块耦合。",
    ),
    WikiPageTemplate(
        page_type="config_deploy",
        slug="config-deploy",
        title="配置与部署",
        order=100,
        required_artifacts=("stack_report", "file_inventory"),
        description="整理环境变量、配置文件、Docker 和部署线索。",
    ),
    WikiPageTemplate(
        page_type="ai_analysis",
        slug="ai-analysis",
        title="AI 与自动化线索",
        order=110,
        required_artifacts=("stack_report", "symbol_index", "dependency_graph"),
        description="解释仓库中与 AI、任务队列、自动化或分析流程有关的线索。",
    ),
    WikiPageTemplate(
        page_type="quality",
        slug="quality",
        title="代码质量",
        order=120,
        required_artifacts=("quality_report", "insight_report"),
        description="汇总质量评分、主要坏味道和优先治理建议。",
    ),
    WikiPageTemplate(
        page_type="security",
        slug="security",
        title="安全风险",
        order=130,
        required_artifacts=("security_report", "insight_report"),
        description="汇总安全提示和后续可接入的安全扫描方向。",
    ),
    WikiPageTemplate(
        page_type="extension_guide",
        slug="extension-guide",
        title="扩展开发指南",
        order=140,
        required_artifacts=("architecture_report", "dependency_graph", "insight_report"),
        description="说明新增功能、接入扫描器或改造模块时优先关注的位置。",
    ),
    WikiPageTemplate(
        page_type="reading_path",
        slug="reading-path",
        title="阅读路径",
        order=150,
        required_artifacts=("project_guide", "symbol_index", "dependency_graph"),
        description="给新读者一条从入口、模块到风险的阅读路线。",
    ),
    WikiPageTemplate(
        page_type="update_history",
        slug="update-history",
        title="更新记录",
        order=160,
        required_artifacts=("project_guide", "file_inventory"),
        description="记录当前 Wiki 对应 commit、生成时间和后续版本对比方向。",
    ),
)


def list_artifact_schemas() -> list[ArtifactSchema]:
    return sorted(
        ARTIFACT_SCHEMAS.values(),
        key=lambda schema: (-schema.retrieval_priority, schema.artifact_type),
    )


def get_artifact_schema(artifact_type: str) -> ArtifactSchema:
    return ARTIFACT_SCHEMAS.get(
        artifact_type,
        ArtifactSchema(
            artifact_type=artifact_type,
            title=artifact_type,
            schema_version="1.0",
            renderer="json",
            retrieval_priority=0,
            description="未注册的分析产物。",
        ),
    )


def list_wiki_page_templates() -> list[WikiPageTemplate]:
    return sorted(WIKI_PAGE_TEMPLATES, key=lambda template: template.order)


def build_artifact_payloads(artifacts: dict[str, dict]) -> list[dict]:
    payloads: list[dict] = []
    for schema in list_artifact_schemas():
        if schema.artifact_type not in artifacts:
            continue
        payloads.append(
            {
                "artifact_type": schema.artifact_type,
                "schema_version": schema.schema_version,
                "renderer": schema.renderer,
                "title": schema.title,
                "content": artifacts[schema.artifact_type],
            }
        )
    return payloads


def artifact_metadata(artifact_types: Iterable[str]) -> list[dict[str, str]]:
    metadata: list[dict[str, str]] = []
    for artifact_type in artifact_types:
        schema = get_artifact_schema(artifact_type)
        metadata.append(
            {
                "artifact_type": schema.artifact_type,
                "schema_version": schema.schema_version,
                "title": schema.title,
                "renderer": schema.renderer,
            }
        )
    return metadata
