from app.code_intelligence.inventory import build_file_inventory
from app.code_intelligence.symbols import extract_symbol_index


def test_extracts_python_symbols_and_fastapi_routes(tmp_path) -> None:
    (tmp_path / "main.py").write_text(
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n"
        "class UserService:\n"
        "    pass\n"
        "@router.get('/users/{user_id}')\n"
        "async def get_user(user_id: str):\n"
        "    return {}\n",
        encoding="utf-8",
    )
    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)

    index = extract_symbol_index(tmp_path, inventory, max_file_bytes=100_000)

    assert index["summary"]["symbol_count"] == 2
    assert index["api_surface"][0]["framework"] == "FastAPI"
    assert index["api_surface"][0]["method"] == "GET"


def test_extracts_next_route_files_and_react_components(tmp_path) -> None:
    route_dir = tmp_path / "app" / "api" / "repos" / "[id]"
    route_dir.mkdir(parents=True)
    (route_dir / "route.ts").write_text("export async function GET() {}", encoding="utf-8")
    (tmp_path / "Component.tsx").write_text(
        "export const RepoCard = () => <div />\n",
        encoding="utf-8",
    )
    inventory = build_file_inventory(tmp_path, max_files=100, max_file_bytes=100_000)

    index = extract_symbol_index(tmp_path, inventory, max_file_bytes=100_000)

    assert any(route["path"] == "/api/repos/:id" for route in index["api_surface"])
    assert any(symbol["name"] == "RepoCard" and symbol["kind"] == "component" for symbol in index["symbols"])

