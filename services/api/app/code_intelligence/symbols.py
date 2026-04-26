from __future__ import annotations

import re
from pathlib import Path

from app.code_intelligence.inventory import read_text_file

PYTHON_CLASS = re.compile(r"^\s*class\s+([A-Za-z_]\w*)\s*(?:\([^)]*\))?:", re.MULTILINE)
PYTHON_FUNCTION = re.compile(r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(", re.MULTILINE)
PYTHON_FASTAPI_ROUTE = re.compile(
    r"^\s*@(?P<router>[A-Za-z_]\w*)\.(?P<method>get|post|put|patch|delete)\(\s*['\"](?P<path>[^'\"]+)['\"]",
    re.MULTILINE,
)

TS_FUNCTION = re.compile(r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*\(")
TS_CLASS = re.compile(r"(?:export\s+)?class\s+([A-Za-z_]\w*)\s*")
TS_COMPONENT = re.compile(r"(?:export\s+)?(?:const|let)\s+([A-Z][A-Za-z0-9_]*)\s*=\s*(?:\([^)]*\)|[A-Za-z_]\w*)\s*=>")
EXPRESS_ROUTE = re.compile(
    r"\b(?P<router>app|router)\.(?P<method>get|post|put|patch|delete)\(\s*['\"](?P<path>[^'\"]+)['\"]"
)


def extract_symbol_index(repo_path: Path, inventory: dict, max_file_bytes: int) -> dict:
    symbols: list[dict] = []
    api_routes: list[dict] = []

    for file in inventory.get("files", []):
        language = file.get("language")
        if language not in {"Python", "TypeScript", "JavaScript"}:
            continue

        text = read_text_file(repo_path, file["path"], max_file_bytes)
        if not text:
            continue

        file_symbols, file_routes = _extract_from_file(file["path"], language, text)
        symbols.extend(file_symbols)
        api_routes.extend(file_routes)

    next_routes = _extract_next_routes(inventory)
    api_routes.extend(next_routes)

    modules = _group_symbols_by_module(symbols)
    return {
        "symbols": symbols[:1000],
        "api_surface": api_routes[:500],
        "modules": modules,
        "summary": {
            "symbol_count": len(symbols),
            "api_route_count": len(api_routes),
            "module_count": len(modules),
        },
    }


def _extract_from_file(path: str, language: str, text: str) -> tuple[list[dict], list[dict]]:
    if language == "Python":
        return _extract_python(path, text)
    if language in {"TypeScript", "JavaScript"}:
        return _extract_typescript_like(path, language, text)
    return [], []


def _extract_python(path: str, text: str) -> tuple[list[dict], list[dict]]:
    symbols = []
    routes = []
    for match in PYTHON_CLASS.finditer(text):
        symbols.append(_symbol(path, "class", match.group(1), _line_number(text, match.start()), "Python"))
    for match in PYTHON_FUNCTION.finditer(text):
        symbols.append(_symbol(path, "function", match.group(1), _line_number(text, match.start()), "Python"))
    for match in PYTHON_FASTAPI_ROUTE.finditer(text):
        routes.append(
            {
                "framework": "FastAPI",
                "method": match.group("method").upper(),
                "path": match.group("path"),
                "file_path": path,
                "line": _line_number(text, match.start()),
                "handler_hint": _nearest_function_after(text, match.end()),
            }
        )
    return symbols, routes


def _extract_typescript_like(path: str, language: str, text: str) -> tuple[list[dict], list[dict]]:
    symbols = []
    routes = []
    for match in TS_CLASS.finditer(text):
        symbols.append(_symbol(path, "class", match.group(1), _line_number(text, match.start()), language))
    for match in TS_FUNCTION.finditer(text):
        symbols.append(_symbol(path, "function", match.group(1), _line_number(text, match.start()), language))
    for match in TS_COMPONENT.finditer(text):
        symbols.append(_symbol(path, "component", match.group(1), _line_number(text, match.start()), language))
    for match in EXPRESS_ROUTE.finditer(text):
        routes.append(
            {
                "framework": "Express",
                "method": match.group("method").upper(),
                "path": match.group("path"),
                "file_path": path,
                "line": _line_number(text, match.start()),
                "handler_hint": None,
            }
        )
    return symbols, routes


def _extract_next_routes(inventory: dict) -> list[dict]:
    routes = []
    for file in inventory.get("files", []):
        path = file["path"]
        if not path.endswith(("/route.ts", "/route.js", "/route.tsx", "/route.jsx")):
            continue
        route_path = path
        for prefix in ("app/", "src/app/"):
            if route_path.startswith(prefix):
                route_path = route_path[len(prefix) :]
        route_path = "/" + route_path.rsplit("/route.", 1)[0]
        route_path = route_path.replace("[", ":").replace("]", "")
        routes.append(
            {
                "framework": "Next.js",
                "method": "ANY",
                "path": route_path,
                "file_path": path,
                "line": 1,
                "handler_hint": "route file",
            }
        )
    return routes


def _symbol(path: str, kind: str, name: str, line: int, language: str) -> dict:
    return {
        "name": name,
        "kind": kind,
        "file_path": path,
        "line": line,
        "language": language,
        "module": _module_name(path),
    }


def _group_symbols_by_module(symbols: list[dict]) -> list[dict]:
    modules: dict[str, dict] = {}
    for symbol in symbols:
        module = modules.setdefault(
            symbol["module"],
            {"name": symbol["module"], "symbol_count": 0, "kinds": {}},
        )
        module["symbol_count"] += 1
        module["kinds"][symbol["kind"]] = module["kinds"].get(symbol["kind"], 0) + 1
    return sorted(modules.values(), key=lambda item: item["symbol_count"], reverse=True)


def _module_name(path: str) -> str:
    parts = path.split("/")
    if parts[0] in {"apps", "services"} and len(parts) >= 2:
        return "/".join(parts[:2])
    return parts[0]


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _nearest_function_after(text: str, offset: int) -> str | None:
    match = PYTHON_FUNCTION.search(text, offset)
    return match.group(1) if match else None

