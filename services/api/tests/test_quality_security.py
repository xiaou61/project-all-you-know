from app.code_intelligence.inventory import build_file_inventory
from app.code_intelligence.quality import run_quality_checks
from app.code_intelligence.security_scan import run_security_scan
from app.code_intelligence.stack_detector import detect_stack


def test_quality_reports_missing_readme(tmp_path) -> None:
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")
    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)
    stack = detect_stack(tmp_path, inventory)

    report = run_quality_checks(inventory, stack)

    assert report["issue_count"] >= 1


def test_security_scan_finds_secret_pattern(tmp_path) -> None:
    (tmp_path / "settings.py").write_text("OPENAI_API_KEY='sk-test12345678901234567890'", encoding="utf-8")
    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)

    report = run_security_scan(tmp_path, inventory, max_file_bytes=100_000)

    assert report["finding_count"] == 1
    assert report["findings"][0]["severity"] == "critical"

