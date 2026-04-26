from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.analysis.nodes import (
    architecture_node,
    dependency_graph_node,
    fetch_repository_node,
    file_inventory_node,
    guide_node,
    index_builder_node,
    insight_node,
    quality_node,
    security_node,
    stack_detect_node,
    symbol_index_node,
)
from app.analysis.state import AnalysisState


@dataclass(frozen=True)
class WorkflowStep:
    name: str
    handler: Callable[[AnalysisState], AnalysisState]
    description: str


REPO_WIKI_WORKFLOW: tuple[WorkflowStep, ...] = (
    WorkflowStep("fetch_repository", fetch_repository_node, "拉取公开 GitHub 仓库快照。"),
    WorkflowStep("file_inventory", file_inventory_node, "生成文件清单和语言分布。"),
    WorkflowStep("stack_detect", stack_detect_node, "识别技术栈、入口文件和启动命令。"),
    WorkflowStep("dependency_graph", dependency_graph_node, "解析外部依赖和内部 import 图。"),
    WorkflowStep("symbol_index", symbol_index_node, "提取符号索引和 API 路由线索。"),
    WorkflowStep("quality", quality_node, "运行基础质量规则。"),
    WorkflowStep("security", security_node, "运行基础安全规则。"),
    WorkflowStep("architecture", architecture_node, "推断架构、组件和数据流。"),
    WorkflowStep("insight", insight_node, "聚合质量、安全、依赖和架构洞察。"),
    WorkflowStep("index_builder", index_builder_node, "构建代码块和检索索引。"),
    WorkflowStep("guide", guide_node, "生成项目说明文档、分析证据和版本化 Wiki。"),
)


def get_workflow_steps(name: str = "repo_wiki_v1") -> tuple[WorkflowStep, ...]:
    if name != "repo_wiki_v1":
        raise ValueError(f"未知分析工作流: {name}")
    return REPO_WIKI_WORKFLOW
