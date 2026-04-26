from typing import Any, Optional, TypedDict


class AnalysisState(TypedDict, total=False):
    job_id: str
    repository_id: str
    repository_url: str
    repository_owner: str
    repository_name: str
    workspace: str
    ai_config: dict[str, Any]
    repo_path: str
    force_rebuild: bool
    previous_commit_sha: Optional[str]
    commit_sha: Optional[str]
    default_branch: Optional[str]
    skipped: bool
    skip_reason: Optional[str]
    stage: str
    inventory: dict[str, Any]
    stack_report: dict[str, Any]
    dependency_graph: dict[str, Any]
    symbol_index: dict[str, Any]
    architecture_report: dict[str, Any]
    quality_report: dict[str, Any]
    security_report: dict[str, Any]
    insight_report: dict[str, Any]
    project_guide: dict[str, Any]
    project_document: dict[str, Any]
    understanding_report: dict[str, Any]
    wiki_version: dict[str, Any]
    code_chunks: list[dict[str, Any]]
    artifacts: list[dict[str, Any]]
