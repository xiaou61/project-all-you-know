def run_quality_checks(inventory: dict, stack_report: dict) -> dict:
    files = inventory.get("files", [])
    file_paths = {file["path"] for file in files}
    issues: list[dict] = []

    if not any(path.lower().startswith("readme") for path in file_paths):
        issues.append(
            {
                "severity": "medium",
                "title": "缺少 README",
                "description": "仓库根目录没有发现 README，首次理解和部署成本会变高。",
            }
        )

    if not any("/test" in path.lower() or path.lower().startswith("test") for path in file_paths):
        issues.append(
            {
                "severity": "medium",
                "title": "未发现测试目录",
                "description": "没有识别到明显的测试目录，后续质量检查可优先补充测试覆盖。",
            }
        )

    large_files = sorted(files, key=lambda file: file["size"], reverse=True)[:5]
    for file in large_files:
        if file["size"] > 120_000 and file["is_text"]:
            issues.append(
                {
                    "severity": "low",
                    "title": "文本文件偏大",
                    "description": f"{file['path']} 体积较大，可能需要拆分或重点审查。",
                    "file_path": file["path"],
                }
            )

    if not stack_report.get("commands"):
        issues.append(
            {
                "severity": "low",
                "title": "未识别启动命令",
                "description": "未从配置文件中识别出 dev/start/test 等命令。",
            }
        )

    score = max(0, 100 - len(issues) * 12)
    return {
        "score": score,
        "issue_count": len(issues),
        "issues": issues,
        "metrics": {
            "total_files": inventory.get("total_files", 0),
            "total_bytes": inventory.get("total_bytes", 0),
            "language_count": len(inventory.get("languages", {})),
        },
    }

