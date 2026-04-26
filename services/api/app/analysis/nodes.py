from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Optional

from app.ai.config import ai_config_from_state, openai_client
from app.analysis.ai_documents import apply_generated_wiki_pages, generate_project_documents
from app.analysis.state import AnalysisState
from app.analysis.registries import build_artifact_payloads
from app.analysis.understanding import build_understanding_report
from app.analysis.wiki import build_wiki_version
from app.code_intelligence.architecture import infer_architecture
from app.code_intelligence.chunker import chunk_text, content_hash
from app.code_intelligence.dependency_graph import build_dependency_graph
from app.code_intelligence.inventory import build_file_inventory, read_text_file
from app.code_intelligence.insights import build_insight_report
from app.code_intelligence.quality import run_quality_checks
from app.code_intelligence.security_scan import run_security_scan
from app.code_intelligence.stack_detector import detect_stack
from app.code_intelligence.symbols import extract_symbol_index
from app.core.config import get_settings


def fetch_repository_node(state: AnalysisState) -> AnalysisState:
    workspace = Path(state["workspace"]).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    repo_path = (workspace / state["repository_id"]).resolve()
    if not _is_relative_to(repo_path, workspace):
        raise RuntimeError("仓库工作目录不安全")

    repo_path = _prepare_repo_path(repo_path, workspace, state)

    _run_git(["clone", "--depth", "1", state["repository_url"], str(repo_path)], workspace)
    commit_sha = _run_git(["-C", str(repo_path), "rev-parse", "HEAD"], workspace).strip()
    default_branch = _run_git(["-C", str(repo_path), "branch", "--show-current"], workspace).strip()

    previous_commit = state.get("previous_commit_sha")
    skipped = bool(previous_commit and previous_commit == commit_sha and not state.get("force_rebuild"))
    return {
        **state,
        "stage": "fetched",
        "repo_path": str(repo_path),
        "commit_sha": commit_sha,
        "default_branch": default_branch or None,
        "skipped": skipped,
        "skip_reason": "commit_unchanged" if skipped else None,
    }


def _prepare_repo_path(repo_path: Path, workspace: Path, state: AnalysisState) -> Path:
    if not repo_path.exists():
        return repo_path
    if _remove_tree(repo_path):
        return repo_path

    job_id = state.get("job_id") or str(int(time.time()))
    fallback_path = (workspace / f"{state['repository_id']}-{job_id}").resolve()
    if not _is_relative_to(fallback_path, workspace):
        raise RuntimeError("仓库备用工作目录不安全")
    if fallback_path.exists() and not _remove_tree(fallback_path):
        fallback_path = (workspace / f"{state['repository_id']}-{job_id}-{int(time.time())}").resolve()
    return fallback_path


def _remove_tree(path: Path) -> bool:
    for _attempt in range(3):
        try:
            shutil.rmtree(path, onerror=_handle_remove_readonly)
            return True
        except OSError:
            time.sleep(0.2)
    return False


def _handle_remove_readonly(function, path, _exc_info) -> None:
    os.chmod(path, 0o700)
    function(path)


def file_inventory_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    settings = get_settings()
    repo_path = Path(state["repo_path"])
    inventory = build_file_inventory(
        repo_path,
        max_files=settings.max_repo_files,
        max_file_bytes=settings.max_file_bytes,
    )
    return {**state, "stage": "inventoried", "inventory": inventory}


def stack_detect_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    stack_report = detect_stack(Path(state["repo_path"]), state["inventory"])
    return {**state, "stage": "stack_detected", "stack_report": stack_report}


def dependency_graph_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    settings = get_settings()
    graph = build_dependency_graph(Path(state["repo_path"]), state["inventory"], settings.max_file_bytes)
    return {**state, "stage": "dependency_graph_built", "dependency_graph": graph}


def symbol_index_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    settings = get_settings()
    index = extract_symbol_index(Path(state["repo_path"]), state["inventory"], settings.max_file_bytes)
    return {**state, "stage": "symbol_index_built", "symbol_index": index}


def quality_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    report = run_quality_checks(state["inventory"], state["stack_report"])
    return {**state, "stage": "quality_checked", "quality_report": report}


def security_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    settings = get_settings()
    report = run_security_scan(Path(state["repo_path"]), state["inventory"], settings.max_file_bytes)
    return {**state, "stage": "security_checked", "security_report": report}


def architecture_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    report = infer_architecture(
        inventory=state["inventory"],
        stack_report=state["stack_report"],
        dependency_graph=state["dependency_graph"],
        quality_report=state["quality_report"],
        security_report=state["security_report"],
    )
    return {**state, "stage": "architecture_inferred", "architecture_report": report}


def insight_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    report = build_insight_report(
        quality_report=state["quality_report"],
        security_report=state["security_report"],
        dependency_graph=state["dependency_graph"],
        architecture_report=state["architecture_report"],
        symbol_index=state["symbol_index"],
    )
    return {**state, "stage": "insight_report_built", "insight_report": report}


def index_builder_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    settings = get_settings()
    repo_path = Path(state["repo_path"])
    chunks: list[dict] = []
    important_paths = _rank_important_files(state["inventory"])

    for file in important_paths:
        text = read_text_file(repo_path, file["path"], settings.max_file_bytes)
        if not text:
            continue
        for index, chunk in enumerate(chunk_text(text)):
            chunks.append(
                {
                    "file_path": file["path"],
                    "language": file.get("language"),
                    "symbol_name": None,
                    "content": chunk,
                    "content_hash": content_hash(f"{file['path']}:{index}:{chunk}"),
                    "metadata": {"chunk_index": index, "source": "file"},
                }
            )

    chunks = _attach_embeddings(chunks, state)
    return {**state, "stage": "indexed", "code_chunks": chunks[:300]}


def guide_node(state: AnalysisState) -> AnalysisState:
    if state.get("skipped"):
        return state
    guide = _build_project_guide(state)
    next_state = {**state, "project_guide": guide}
    wiki_version = build_wiki_version(next_state)
    generated_documents = generate_project_documents(next_state, wiki_version)
    project_document = generated_documents["project_document"]
    wiki_version = apply_generated_wiki_pages(
        wiki_version,
        generated_documents["wiki_pages"],
        generated_documents["generation_mode"],
    )
    understanding_report = build_understanding_report(
        {**next_state, "project_document": project_document},
        wiki_version,
        generated_documents["generation_mode"],
    )
    next_state = {
        **next_state,
        "project_document": project_document,
        "understanding_report": understanding_report,
    }
    artifacts = build_artifact_payloads(
        {
            "understanding_report": understanding_report,
            "project_document": project_document,
            "file_inventory": next_state["inventory"],
            "stack_report": next_state["stack_report"],
            "dependency_graph": next_state["dependency_graph"],
            "symbol_index": next_state["symbol_index"],
            "api_surface": {"routes": next_state["symbol_index"].get("api_surface", [])},
            "architecture_report": next_state["architecture_report"],
            "insight_report": next_state["insight_report"],
            "quality_report": next_state["quality_report"],
            "security_report": next_state["security_report"],
            "project_guide": guide,
        }
    )
    return {
        **next_state,
        "stage": "wiki_built",
        "artifacts": artifacts,
        "wiki_version": wiki_version,
    }


def _build_project_guide(state: AnalysisState) -> dict:
    stack = state["stack_report"]
    inventory = state["inventory"]
    prompt_payload = {
        "repository": f"{state['repository_owner']}/{state['repository_name']}",
        "languages": inventory.get("languages", {}),
        "frameworks": stack.get("frameworks", []),
        "entrypoints": stack.get("entrypoints", []),
        "commands": stack.get("commands", {}),
        "quality": state["quality_report"],
        "security": state["security_report"],
        "architecture": state["architecture_report"],
        "symbols": state["symbol_index"].get("summary", {}),
    }
    ai_summary = _try_openai_summary(prompt_payload, state)

    summary = ai_summary or _fallback_summary(prompt_payload)
    return {
        "summary": summary,
        "repository": prompt_payload["repository"],
        "languages": prompt_payload["languages"],
        "frameworks": prompt_payload["frameworks"],
        "entrypoints": prompt_payload["entrypoints"],
        "commands": prompt_payload["commands"],
        "architecture_style": prompt_payload["architecture"].get("style"),
        "recommended_reading": [
            file["path"] for file in _rank_important_files(inventory)[:12]
        ],
    }


def _rank_important_files(inventory: dict) -> list[dict]:
    files = inventory.get("files", [])

    def score(file: dict) -> tuple[int, str]:
        path = file["path"].lower()
        value = 0
        if path.startswith("readme"):
            value += 100
        if path in {"package.json", "pyproject.toml", "requirements.txt", "docker-compose.yml"}:
            value += 80
        if path.endswith(("main.py", "app.py", "page.tsx", "layout.tsx", "server.js", "index.ts")):
            value += 60
        if "/app/" in path or "/src/" in path or path.startswith(("app/", "src/", "services/")):
            value += 20
        if file.get("language") in {"TypeScript", "Python", "JavaScript", "Go", "Java", "Rust"}:
            value += 10
        return (-value, file["path"])

    return sorted(files, key=score)


def _try_openai_summary(payload: dict, state: AnalysisState) -> Optional[str]:
    ai_config = ai_config_from_state(state)
    if not ai_config:
        return None

    try:
        client = openai_client(ai_config)
        response = client.chat.completions.create(
            model=ai_config.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是资深代码架构师，请用中文简洁总结仓库用途、技术栈和阅读路径。",
                },
                {
                    "role": "user",
                    "content": json.dumps(payload, ensure_ascii=False),
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content
    except Exception:
        return None


def _attach_embeddings(chunks: list[dict], state: AnalysisState) -> list[dict]:
    ai_config = ai_config_from_state(state)
    if not ai_config or not chunks:
        return chunks

    try:
        client = openai_client(ai_config)
        inputs = [chunk["content"][:6000] for chunk in chunks[:200]]
        response = client.embeddings.create(model=ai_config.embedding_model, input=inputs)
        for chunk, item in zip(chunks, response.data):
            chunk["embedding"] = item.embedding
    except Exception:
        pass
    return chunks


def _fallback_summary(payload: dict) -> str:
    frameworks = "、".join(payload["frameworks"]) or "暂未识别到明确框架"
    languages = "、".join(payload["languages"].keys()) or "暂未识别到主要语言"
    entrypoints = "、".join(payload["entrypoints"][:5]) or "暂未识别到入口文件"
    return (
        f"该仓库 {payload['repository']} 主要语言为 {languages}，框架线索为 {frameworks}。"
        f"建议先阅读 {entrypoints}，再结合配置文件和核心目录理解启动方式、模块边界和风险点。"
    )


def _run_git(args: list[str], cwd: Path) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return completed.stdout


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False
