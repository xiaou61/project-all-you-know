from app.analysis.wiki import build_wiki_version


def test_build_wiki_version_creates_ordered_pages() -> None:
    wiki = build_wiki_version(
        {
            "repository_owner": "openai",
            "repository_name": "example",
            "commit_sha": "abc123",
            "inventory": {"languages": {"Python": 3}},
            "stack_report": {
                "frameworks": ["FastAPI"],
                "entrypoints": ["app/main.py"],
                "commands": {"start": "uvicorn app.main:app"},
                "package_managers": ["pip"],
            },
            "dependency_graph": {
                "summary": {"internal_edge_count": 2},
                "hotspots": [{"file_path": "app/main.py", "outgoing_edges": 4}],
            },
            "symbol_index": {
                "api_surface": [
                    {
                        "method": "GET",
                        "path": "/health",
                        "framework": "FastAPI",
                        "file_path": "app/main.py",
                        "line": 12,
                    }
                ],
                "modules": [{"name": "app", "symbol_count": 5}],
            },
            "architecture_report": {
                "style": "modular monolith",
                "components": [{"name": "API", "kind": "service", "description": "HTTP 入口"}],
                "data_flow": [{"from": "API", "to": "DB", "description": "读取数据"}],
                "risk_summary": [],
                "extension_points": [],
            },
            "quality_report": {"score": 88, "issues": []},
            "security_report": {"findings": []},
            "insight_report": {"findings": []},
            "project_guide": {
                "summary": "这是一个示例项目。",
                "languages": {"Python": 3},
                "frameworks": ["FastAPI"],
                "entrypoints": ["app/main.py"],
                "recommended_reading": ["README.md", "app/main.py"],
            },
        }
    )

    assert wiki["generator"] == "repo_wiki_v1"
    assert wiki["commit_sha"] == "abc123"
    assert [page["slug"] for page in wiki["pages"]] == [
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
    assert "这是一个示例项目" in wiki["pages"][0]["body"]
    assert "## Relevant source files" in wiki["pages"][0]["body"]
    api_page = next(page for page in wiki["pages"] if page["slug"] == "api")
    assert "`GET /health`" in api_page["body"]
    source_files = [
        source
        for artifact in api_page["source_artifacts"]
        for source in artifact.get("files", [])
    ]
    assert any(source["path"] == "app/main.py" for source in source_files)
