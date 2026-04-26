from __future__ import annotations

import re
from pathlib import Path

from app.code_intelligence.inventory import read_text_file

SECRET_PATTERNS = [
    ("OpenAI API Key", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Private Key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----")),
    ("Generic Token Assignment", re.compile(r"(?i)(api[_-]?key|secret|token)\s*=\s*['\"][^'\"]{16,}['\"]")),
]

DANGEROUS_PATTERNS = [
    ("Shell Execution", re.compile(r"\b(exec|eval|subprocess\.Popen|child_process\.exec)\b")),
    ("Disabled TLS Verify", re.compile(r"verify\s*=\s*False")),
]


def run_security_scan(repo_path: Path, inventory: dict, max_file_bytes: int) -> dict:
    findings: list[dict] = []
    for file in inventory.get("files", []):
        path = file["path"]
        if not file.get("is_text"):
            continue
        if Path(path).name in {".env", ".env.local", ".env.production"}:
            findings.append(
                {
                    "severity": "high",
                    "title": "环境变量文件出现在仓库中",
                    "file_path": path,
                    "description": "公开仓库中不应提交 .env 文件。",
                }
            )
        text = read_text_file(repo_path, path, max_file_bytes)
        if not text:
            continue
        matched_specific_secret = False
        for title, pattern in SECRET_PATTERNS:
            if title == "Generic Token Assignment" and matched_specific_secret:
                continue
            if pattern.search(text):
                findings.append(
                    {
                        "severity": "critical",
                        "title": f"疑似硬编码密钥：{title}",
                        "file_path": path,
                        "description": "发现疑似敏感凭据模式，请人工确认并轮换密钥。",
                    }
                )
                if title != "Generic Token Assignment":
                    matched_specific_secret = True
        for title, pattern in DANGEROUS_PATTERNS:
            if pattern.search(text):
                findings.append(
                    {
                        "severity": "medium",
                        "title": f"发现高风险代码模式：{title}",
                        "file_path": path,
                        "description": "该模式需要结合上下文审查，避免命令注入或安全配置失效。",
                    }
                )

    return {
        "finding_count": len(findings),
        "findings": findings[:100],
        "scanner": "basic-static-patterns",
    }
