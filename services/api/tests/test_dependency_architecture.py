import json

from app.code_intelligence.architecture import infer_architecture
from app.code_intelligence.dependency_graph import build_dependency_graph
from app.code_intelligence.inventory import build_file_inventory
from app.code_intelligence.quality import run_quality_checks
from app.code_intelligence.security_scan import run_security_scan
from app.code_intelligence.stack_detector import detect_stack


def test_dependency_graph_extracts_external_and_internal_edges(tmp_path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"next": "15.0.0"}}),
        encoding="utf-8",
    )
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "page.tsx").write_text(
        "import Link from 'next/link';\nimport Header from './Header';\n",
        encoding="utf-8",
    )
    (tmp_path / "app" / "Header.tsx").write_text("export default function Header() {}", encoding="utf-8")
    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)

    graph = build_dependency_graph(tmp_path, inventory, max_file_bytes=100_000)

    assert graph["summary"]["external_dependency_count"] == 1
    assert any(edge["target"] == "./Header" and edge["type"] == "internal" for edge in graph["internal_edges"])


def test_architecture_report_detects_web_component(tmp_path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"next": "15.0.0", "react": "19.0.0"}}),
        encoding="utf-8",
    )
    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)
    stack = detect_stack(tmp_path, inventory)
    dependency_graph = build_dependency_graph(tmp_path, inventory, max_file_bytes=100_000)
    quality = run_quality_checks(inventory, stack)
    security = run_security_scan(tmp_path, inventory, max_file_bytes=100_000)

    report = infer_architecture(inventory, stack, dependency_graph, quality, security)

    assert report["style"] == "frontend-web-app"
    assert any(component["name"] == "web" for component in report["components"])
    assert report["analysis_passes"]
    assert "diagram" in report
