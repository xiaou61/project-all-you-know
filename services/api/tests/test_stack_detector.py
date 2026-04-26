import json

from app.code_intelligence.inventory import build_file_inventory
from app.code_intelligence.stack_detector import detect_stack


def test_detects_nextjs_stack(tmp_path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "dependencies": {"next": "15.0.0", "react": "19.0.0"},
                "scripts": {"dev": "next dev", "build": "next build"},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "page.tsx").write_text("export default function Page() {}", encoding="utf-8")

    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)
    report = detect_stack(tmp_path, inventory)

    assert "Next.js" in report["frameworks"]
    assert "React" in report["frameworks"]
    assert report["commands"]["dev"] == "next dev"

