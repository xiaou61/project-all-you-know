from app.code_intelligence.insights import build_insight_report


def test_insight_report_aggregates_security_and_quality_findings() -> None:
    report = build_insight_report(
        quality_report={
            "issues": [
                {
                    "severity": "medium",
                    "title": "缺少 README",
                    "description": "缺少说明",
                }
            ]
        },
        security_report={
            "findings": [
                {
                    "severity": "critical",
                    "title": "疑似硬编码密钥",
                    "description": "发现 token",
                    "file_path": "settings.py",
                }
            ]
        },
        dependency_graph={"summary": {"external_dependency_count": 130, "internal_edge_count": 0}},
        architecture_report={"summary": {"component_count": 1}, "risk_summary": []},
        symbol_index={"summary": {"symbol_count": 2, "api_route_count": 1}},
    )

    assert report["finding_count"] == 3
    assert report["counts"]["critical"] == 1
    assert report["score"] < 100
    assert report["findings"][0]["severity"] == "critical"

