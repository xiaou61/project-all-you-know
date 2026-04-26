from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

from app.code_intelligence.inventory import read_text_file

IMPORT_PATTERNS = {
    "Python": [
        re.compile(r"^\s*from\s+([a-zA-Z_][\w.]*)\s+import\s+", re.MULTILINE),
        re.compile(r"^\s*import\s+([a-zA-Z_][\w.]*)", re.MULTILINE),
    ],
    "TypeScript": [
        re.compile(r"from\s+['\"]([^'\"]+)['\"]"),
        re.compile(r"import\s+['\"]([^'\"]+)['\"]"),
    ],
    "JavaScript": [
        re.compile(r"from\s+['\"]([^'\"]+)['\"]"),
        re.compile(r"require\(['\"]([^'\"]+)['\"]\)"),
    ],
}


def build_dependency_graph(repo_path: Path, inventory: dict, max_file_bytes: int) -> dict:
    files = inventory.get("files", [])
    external_dependencies = _external_dependencies(repo_path)
    internal_edges = _internal_edges(repo_path, files, max_file_bytes)
    module_counts = _module_counts(files)

    hotspots = sorted(
        _outgoing_counts(internal_edges).items(),
        key=lambda item: item[1],
        reverse=True,
    )[:20]

    return {
        "external_dependencies": external_dependencies[:300],
        "internal_edges": internal_edges[:500],
        "module_counts": module_counts,
        "hotspots": [{"file_path": path, "outgoing_edges": count} for path, count in hotspots],
        "summary": {
            "external_dependency_count": len(external_dependencies),
            "internal_edge_count": len(internal_edges),
            "module_count": len(module_counts),
        },
    }


def _external_dependencies(repo_path: Path) -> list[dict]:
    dependencies: list[dict] = []
    dependencies.extend(_package_json_dependencies(repo_path / "package.json"))
    dependencies.extend(_requirements_dependencies(repo_path / "requirements.txt"))
    dependencies.extend(_pyproject_dependencies(repo_path / "pyproject.toml"))
    dependencies.extend(_go_mod_dependencies(repo_path / "go.mod"))
    dependencies.extend(_cargo_dependencies(repo_path / "Cargo.toml"))
    return dependencies


def _package_json_dependencies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    results = []
    for group in ["dependencies", "devDependencies", "peerDependencies"]:
        for name, version in payload.get(group, {}).items():
            results.append(
                {
                    "name": name,
                    "version": str(version),
                    "ecosystem": "npm",
                    "group": group,
                    "source": "package.json",
                }
            )
    return results


def _requirements_dependencies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    results = []
    for line in _safe_lines(path):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("-"):
            continue
        name = re.split(r"[<>=~! ]", stripped, maxsplit=1)[0]
        if name:
            results.append(
                {
                    "name": name,
                    "version": stripped[len(name) :].strip() or None,
                    "ecosystem": "pypi",
                    "group": "runtime",
                    "source": "requirements.txt",
                }
            )
    return results


def _pyproject_dependencies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    results = []
    for match in re.finditer(r"['\"]([A-Za-z0-9_.-]+)([<>=~!][^'\"]+)?['\"]", text):
        name = match.group(1)
        if name.lower() in {"dev", "test", "docs"}:
            continue
        results.append(
            {
                "name": name,
                "version": match.group(2) or None,
                "ecosystem": "pypi",
                "group": "project",
                "source": "pyproject.toml",
            }
        )
    return _dedupe_dependencies(results)


def _go_mod_dependencies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    results = []
    for line in _safe_lines(path):
        stripped = line.strip()
        if not stripped or stripped.startswith(("module", "go", "require", ")", "(")):
            continue
        parts = stripped.split()
        if len(parts) >= 2:
            results.append(
                {
                    "name": parts[0],
                    "version": parts[1],
                    "ecosystem": "go",
                    "group": "runtime",
                    "source": "go.mod",
                }
            )
    return results


def _cargo_dependencies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    results = []
    in_dependencies = False
    for line in _safe_lines(path):
        stripped = line.strip()
        if stripped.startswith("["):
            in_dependencies = stripped in {"[dependencies]", "[dev-dependencies]"}
            continue
        if not in_dependencies or not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, version = stripped.split("=", 1)
        results.append(
            {
                "name": name.strip(),
                "version": version.strip().strip('"'),
                "ecosystem": "cargo",
                "group": "runtime",
                "source": "Cargo.toml",
            }
        )
    return results


def _internal_edges(repo_path: Path, files: list[dict], max_file_bytes: int) -> list[dict]:
    edges: list[dict] = []
    known_paths = {file["path"] for file in files}
    for file in files:
        language = file.get("language")
        if language not in IMPORT_PATTERNS:
            continue
        text = read_text_file(repo_path, file["path"], max_file_bytes)
        if not text:
            continue
        for target in _extract_imports(text, IMPORT_PATTERNS[language]):
            edge_type = "internal" if _looks_internal_import(target, known_paths) else "external"
            edges.append(
                {
                    "source": file["path"],
                    "target": target,
                    "type": edge_type,
                    "language": language,
                }
            )
    return edges


def _extract_imports(text: str, patterns: Iterable[re.Pattern]) -> list[str]:
    imports: list[str] = []
    for pattern in patterns:
        imports.extend(match.group(1) for match in pattern.finditer(text))
    return sorted(set(imports))


def _looks_internal_import(target: str, known_paths: set[str]) -> bool:
    if target.startswith((".", "@/")):
        return True
    normalized = target.replace(".", "/")
    return any(path.startswith(normalized) for path in known_paths)


def _module_counts(files: list[dict]) -> list[dict]:
    modules: dict[str, dict] = {}
    for file in files:
        module = file["path"].split("/", 1)[0]
        item = modules.setdefault(module, {"name": module, "file_count": 0, "languages": {}})
        item["file_count"] += 1
        language = file.get("language") or "Other"
        item["languages"][language] = item["languages"].get(language, 0) + 1
    return sorted(modules.values(), key=lambda item: item["file_count"], reverse=True)


def _outgoing_counts(edges: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for edge in edges:
        counts[edge["source"]] = counts.get(edge["source"], 0) + 1
    return counts


def _safe_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _dedupe_dependencies(dependencies: list[dict]) -> list[dict]:
    seen: set[tuple[str, str, str]] = set()
    results = []
    for dependency in dependencies:
        key = (dependency["ecosystem"], dependency["name"].lower(), dependency["source"])
        if key in seen:
            continue
        seen.add(key)
        results.append(dependency)
    return results

