from app.analysis.ai_documents import (
    apply_generated_wiki_pages,
    build_fallback_project_document,
)


def test_fallback_project_document_is_markdown_and_grounded() -> None:
    state = {
        "repository_owner": "acme",
        "repository_name": "shop",
        "project_guide": {
            "summary": "这是一个电商项目。",
            "recommended_reading": ["README.md", "app/main.py"],
        },
        "stack_report": {
            "frameworks": ["FastAPI"],
            "entrypoints": ["app/main.py"],
            "commands": {"start": "uvicorn app.main:app"},
        },
        "architecture_report": {
            "style": "modular monolith",
            "components": [{"name": "API", "description": "HTTP 服务"}],
        },
        "quality_report": {"score": 90, "issues": []},
        "security_report": {"findings": []},
    }
    wiki = {"pages": [{"slug": "overview", "summary": "项目概览"}]}

    document = build_fallback_project_document(state, wiki)

    assert document["title"] == "项目说明文档"
    assert "# acme/shop 项目说明文档" in document["body"]
    assert "`README.md`" in document["body"]


def test_apply_generated_wiki_pages_replaces_known_pages_only() -> None:
    wiki = {
        "generator": "repo_wiki_v1",
        "pages": [
            {"page_type": "overview", "slug": "overview", "title": "旧标题", "summary": "旧", "body": "旧", "order": 10},
            {
                "page_type": "quick_start",
                "slug": "quick-start",
                "title": "快速开始",
                "summary": "旧",
                "body": "旧",
                "order": 20,
            },
        ],
    }

    updated = apply_generated_wiki_pages(
        wiki,
        [
            {"slug": "overview", "title": "项目总览", "summary": "新", "body": "AI 正文"},
            {"slug": "unknown", "title": "未知", "summary": "无", "body": "不应进入"},
        ],
        "ai",
    )

    assert updated["generator"] == "ai_repo_wiki_v1"
    assert updated["pages"][0]["body"] == "AI 正文"
    assert updated["pages"][1]["body"] == "旧"
