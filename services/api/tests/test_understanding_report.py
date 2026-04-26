from app.analysis.understanding import build_understanding_report


def test_understanding_report_exposes_coverage_plan_and_questions() -> None:
    state = {
        "repository_owner": "acme",
        "repository_name": "shop",
        "commit_sha": "abc123",
        "ai_config": {"model": "gpt-5.5"},
        "inventory": {
            "total_files": 4,
            "files": [
                {"path": "README.md", "is_text": True},
                {"path": "app/main.py", "is_text": True},
                {"path": "app/routes.py", "is_text": True},
                {"path": "logo.png", "is_text": False},
            ],
            "skipped": [{"path": "dist/app.js", "reason": "ignored"}],
        },
        "stack_report": {"entrypoints": ["app/main.py"]},
        "project_guide": {"recommended_reading": ["README.md", "app/main.py"]},
        "architecture_report": {
            "components": [{"name": "API", "files": ["app/routes.py"]}],
            "deep_dive_questions": ["认证流程在哪里处理？"],
        },
        "dependency_graph": {"hotspots": [{"file_path": "app/routes.py", "outgoing_edges": 3}]},
        "symbol_index": {
            "api_surface": [
                {"method": "GET", "path": "/health", "file_path": "app/routes.py"}
            ]
        },
        "code_chunks": [
            {"file_path": "README.md", "content": "docs"},
            {"file_path": "app/main.py", "content": "app"},
        ],
    }
    wiki = {
        "pages": [
            {
                "slug": "overview",
                "title": "项目总览",
                "summary": "解释项目是什么。",
                "body": "# 项目总览",
                "order": 10,
                "source_artifacts": [
                    {"artifact_type": "project_guide"},
                    {
                        "artifact_type": "source_files",
                        "files": [{"path": "README.md", "kind": "recommended", "reason": "推荐阅读路径"}],
                    },
                ],
            }
        ]
    }

    report = build_understanding_report(state, wiki, "ai")

    assert report["coverage"]["scanned_files"] == 4
    assert report["coverage"]["indexed_files"] == 2
    assert report["coverage"]["skipped_reasons"]["ignored"] == 1
    assert report["wiki_plan"][0]["slug"] == "overview"
    assert report["wiki_catalog"]["root_sections"][0]["id"] == "start-here"
    assert report["wiki_catalog"]["page_index"]["overview"]["source_files"][0]["path"] == "README.md"
    assert report["wiki_catalog"]["stats"]["source_file_count"] >= 1
    assert any(item["path"] == "app/routes.py" for item in report["source_references"])
    assert report["suggested_questions"][0]["prompt"] == "认证流程在哪里处理？"
