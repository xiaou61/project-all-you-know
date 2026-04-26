from app.analysis.registries import (
    get_artifact_schema,
    list_artifact_schemas,
    list_wiki_page_templates,
)
from app.analysis.workflow import get_workflow_steps


def test_current_artifact_types_are_registered() -> None:
    artifact_types = {schema.artifact_type for schema in list_artifact_schemas()}

    assert {
        "project_document",
        "file_inventory",
        "stack_report",
        "dependency_graph",
        "symbol_index",
        "api_surface",
        "architecture_report",
        "insight_report",
        "quality_report",
        "security_report",
        "project_guide",
        "understanding_report",
    }.issubset(artifact_types)


def test_unknown_artifact_gets_safe_json_renderer() -> None:
    schema = get_artifact_schema("future_report")

    assert schema.title == "future_report"
    assert schema.renderer == "json"
    assert schema.retrieval_priority == 0


def test_wiki_templates_have_stable_order_and_required_sources() -> None:
    templates = list_wiki_page_templates()

    assert [template.slug for template in templates] == [
        "overview",
        "project-document",
        "quick-start",
        "directory-structure",
        "architecture",
        "core-modules",
        "core-flows",
        "api",
        "data-model",
        "dependencies",
        "config-deploy",
        "ai-analysis",
        "quality",
        "security",
        "extension-guide",
        "reading-path",
        "update-history",
    ]
    assert all(template.required_artifacts for template in templates)


def test_repo_wiki_workflow_is_manifest_driven() -> None:
    steps = get_workflow_steps()
    names = [step.name for step in steps]

    assert names[0] == "fetch_repository"
    assert names[-1] == "guide"
    assert len(names) == len(set(names))
