from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".next",
    ".nuxt",
    ".turbo",
    ".venv",
    "__pycache__",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "target",
    "vendor",
}

IGNORED_SUFFIXES = {
    ".7z",
    ".avif",
    ".bmp",
    ".class",
    ".dll",
    ".dylib",
    ".exe",
    ".gif",
    ".ico",
    ".jar",
    ".jpeg",
    ".jpg",
    ".lockb",
    ".mp3",
    ".mp4",
    ".o",
    ".pdf",
    ".png",
    ".pyc",
    ".so",
    ".webp",
    ".zip",
}

LANGUAGE_BY_SUFFIX = {
    ".css": "CSS",
    ".go": "Go",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".md": "Markdown",
    ".py": "Python",
    ".rs": "Rust",
    ".sql": "SQL",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".vue": "Vue",
    ".yml": "YAML",
    ".yaml": "YAML",
}


@dataclass(frozen=True)
class InventoryFile:
    path: str
    size: int
    suffix: str
    language: Optional[str]
    is_text: bool


def build_file_inventory(
    repo_path: Path,
    max_files: int,
    max_file_bytes: int,
) -> dict:
    files: list[InventoryFile] = []
    skipped: list[dict] = []

    for file_path in repo_path.rglob("*"):
        if not file_path.is_file():
            continue

        relative = file_path.relative_to(repo_path)
        relative_text = relative.as_posix()
        if _has_ignored_part(relative) or file_path.suffix.lower() in IGNORED_SUFFIXES:
            skipped.append({"path": relative_text, "reason": "ignored"})
            continue

        size = file_path.stat().st_size
        if size > max_file_bytes:
            skipped.append({"path": relative_text, "reason": "too_large", "size": size})
            continue

        is_text = not _looks_binary(file_path)
        files.append(
            InventoryFile(
                path=relative_text,
                size=size,
                suffix=file_path.suffix.lower(),
                language=LANGUAGE_BY_SUFFIX.get(file_path.suffix.lower()),
                is_text=is_text,
            )
        )

        if len(files) >= max_files:
            skipped.append({"path": "...", "reason": "max_files_reached"})
            break

    languages: dict[str, int] = {}
    for item in files:
        if item.language:
            languages[item.language] = languages.get(item.language, 0) + 1

    return {
        "total_files": len(files),
        "total_bytes": sum(item.size for item in files),
        "languages": languages,
        "files": [asdict(item) for item in sorted(files, key=lambda file: file.path)],
        "skipped": skipped[:200],
    }


def read_text_file(repo_path: Path, relative_path: str, max_file_bytes: int) -> Optional[str]:
    file_path = (repo_path / relative_path).resolve()
    if not _is_relative_to(file_path, repo_path.resolve()):
        return None
    if not file_path.exists() or file_path.stat().st_size > max_file_bytes:
        return None
    if _looks_binary(file_path):
        return None
    return file_path.read_text(encoding="utf-8", errors="replace")


def _has_ignored_part(relative: Path) -> bool:
    return any(part in IGNORED_DIRS for part in relative.parts)


def _looks_binary(path: Path) -> bool:
    try:
        chunk = path.read_bytes()[:2048]
    except OSError:
        return True
    return b"\x00" in chunk


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False
