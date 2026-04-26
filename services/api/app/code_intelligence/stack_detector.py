from __future__ import annotations

import json
from pathlib import Path


def detect_stack(repo_path: Path, inventory: dict) -> dict:
    file_paths = {file["path"] for file in inventory.get("files", [])}
    languages = inventory.get("languages", {})
    frameworks: set[str] = set()
    package_managers: set[str] = set()
    commands: dict[str, str] = {}
    entrypoints: list[str] = []

    package_json = _read_json(repo_path / "package.json")
    if package_json:
        package_managers.add(_detect_node_package_manager(file_paths))
        dependencies = {
            **package_json.get("dependencies", {}),
            **package_json.get("devDependencies", {}),
        }
        for package, framework in {
            "next": "Next.js",
            "react": "React",
            "vue": "Vue",
            "@angular/core": "Angular",
            "express": "Express",
            "fastify": "Fastify",
            "nestjs": "NestJS",
            "vite": "Vite",
        }.items():
            if package in dependencies:
                frameworks.add(framework)
        for name, command in package_json.get("scripts", {}).items():
            if name in {"dev", "start", "build", "test", "lint"}:
                commands[name] = command

    if "pyproject.toml" in file_paths or "requirements.txt" in file_paths:
        package_managers.add("pip/poetry")
        if "services/api/app/main.py" in file_paths:
            entrypoints.append("services/api/app/main.py")
        for path in file_paths:
            if path.endswith("main.py") or path.endswith("app.py"):
                entrypoints.append(path)
        requirement_text = _read_text(repo_path / "requirements.txt")
        pyproject_text = _read_text(repo_path / "pyproject.toml")
        joined = f"{requirement_text}\n{pyproject_text}".lower()
        for marker, framework in {
            "fastapi": "FastAPI",
            "django": "Django",
            "flask": "Flask",
            "langgraph": "LangGraph",
            "langchain": "LangChain",
            "celery": "Celery",
        }.items():
            if marker in joined:
                frameworks.add(framework)

    if "go.mod" in file_paths:
        package_managers.add("go modules")
        entrypoints.extend(path for path in file_paths if path.endswith("main.go"))

    if "pom.xml" in file_paths:
        package_managers.add("Maven")
        frameworks.add("Java")

    if "Cargo.toml" in file_paths:
        package_managers.add("Cargo")
        frameworks.add("Rust")
        if "src/main.rs" in file_paths:
            entrypoints.append("src/main.rs")

    for candidate in [
        "apps/web/app/page.tsx",
        "app/page.tsx",
        "src/main.tsx",
        "src/App.tsx",
        "server.js",
        "index.js",
    ]:
        if candidate in file_paths:
            entrypoints.append(candidate)

    return {
        "languages": languages,
        "frameworks": sorted(frameworks),
        "package_managers": sorted(package_managers),
        "commands": commands,
        "entrypoints": sorted(set(entrypoints)),
        "config_files": sorted(path for path in file_paths if _is_config_file(path)),
    }


def _detect_node_package_manager(file_paths: set[str]) -> str:
    if "pnpm-lock.yaml" in file_paths:
        return "pnpm"
    if "yarn.lock" in file_paths:
        return "yarn"
    if "package-lock.json" in file_paths:
        return "npm"
    return "npm"


def _is_config_file(path: str) -> bool:
    names = {
        ".eslintrc",
        ".prettierrc",
        "Dockerfile",
        "docker-compose.yml",
        "next.config.js",
        "next.config.mjs",
        "package.json",
        "pyproject.toml",
        "requirements.txt",
        "tsconfig.json",
    }
    return Path(path).name in names or path.endswith((".config.js", ".config.ts", ".yml", ".yaml"))


def _read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")

