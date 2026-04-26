from __future__ import annotations

import hashlib
from typing import Optional

SEVERITY_WEIGHT = {
    "critical": 30,
    "high": 18,
    "medium": 10,
    "low": 4,
    "info": 1,
}


def build_insight_report(
    quality_report: dict,
    security_report: dict,
    dependency_graph: dict,
    architecture_report: dict,
    symbol_index: dict,
) -> dict:
    findings: list[dict] = []
    findings.extend(_quality_findings(quality_report))
    findings.extend(_security_findings(security_report))
    findings.extend(_dependency_findings(dependency_graph))
    findings.extend(_architecture_findings(architecture_report))
    findings.extend(_symbol_findings(symbol_index))

    findings = _dedupe_findings(findings)
    findings.sort(key=lambda item: (SEVERITY_WEIGHT.get(item["severity"], 0), item["title"]), reverse=True)
    counts = _severity_counts(findings)
    score = max(0, 100 - sum(SEVERITY_WEIGHT.get(item["severity"], 0) for item in findings))

    return {
        "score": score,
        "counts": counts,
        "finding_count": len(findings),
        "findings": findings[:200],
        "summary": _summary(score, counts, findings),
    }


def _quality_findings(report: dict) -> list[dict]:
    return [
        _finding(
            kind="quality",
            severity=issue.get("severity", "medium"),
            title=issue.get("title", "质量问题"),
            description=issue.get("description", ""),
            file_path=issue.get("file_path"),
            source="quality_report",
        )
        for issue in report.get("issues", [])
    ]


def _security_findings(report: dict) -> list[dict]:
    return [
        _finding(
            kind="security",
            severity=finding.get("severity", "high"),
            title=finding.get("title", "安全风险"),
            description=finding.get("description", ""),
            file_path=finding.get("file_path"),
            source="security_report",
        )
        for finding in report.get("findings", [])
    ]


def _dependency_findings(graph: dict) -> list[dict]:
    findings = []
    dependency_count = graph.get("summary", {}).get("external_dependency_count", 0)
    edge_count = graph.get("summary", {}).get("internal_edge_count", 0)
    if dependency_count > 120:
        findings.append(
            _finding(
                kind="dependency",
                severity="medium",
                title="外部依赖数量偏多",
                description=f"识别到 {dependency_count} 个外部依赖，后续应接入 OSV、npm audit 或 pip-audit 做漏洞确认。",
                source="dependency_graph",
            )
        )
    if edge_count > 400:
        findings.append(
            _finding(
                kind="architecture",
                severity="low",
                title="内部依赖关系较复杂",
                description=f"识别到 {edge_count} 条内部依赖边，建议后续分析模块边界和循环依赖。",
                source="dependency_graph",
            )
        )
    for hotspot in graph.get("hotspots", [])[:5]:
        if hotspot.get("outgoing_edges", 0) >= 12:
            findings.append(
                _finding(
                    kind="dependency",
                    severity="low",
                    title="依赖热点文件",
                    description=f"{hotspot['file_path']} 有 {hotspot['outgoing_edges']} 条出边，可能承担过多协调职责。",
                    file_path=hotspot["file_path"],
                    source="dependency_graph",
                )
            )
    return findings


def _architecture_findings(report: dict) -> list[dict]:
    findings = []
    component_count = report.get("summary", {}).get("component_count", 0)
    if component_count == 0:
        findings.append(
            _finding(
                kind="architecture",
                severity="low",
                title="架构组件识别不足",
                description="未识别到明确架构组件，可能是仓库结构较特殊或分析规则需要扩展。",
                source="architecture_report",
            )
        )
    for risk in report.get("risk_summary", [])[:10]:
        findings.append(
            _finding(
                kind=risk.get("kind", "architecture"),
                severity=risk.get("severity", "low"),
                title=risk.get("title", "架构风险"),
                description=risk.get("description", ""),
                file_path=risk.get("file_path"),
                source="architecture_report",
            )
        )
    return findings


def _symbol_findings(index: dict) -> list[dict]:
    summary = index.get("summary", {})
    symbol_count = summary.get("symbol_count", 0)
    route_count = summary.get("api_route_count", 0)
    findings = []
    if route_count > 0 and symbol_count == 0:
        findings.append(
            _finding(
                kind="analysis",
                severity="low",
                title="API 已识别但符号覆盖不足",
                description="识别到 API 路由，但没有提取到函数/类/组件符号，后续可增强 tree-sitter 解析。",
                source="symbol_index",
            )
        )
    return findings


def _finding(
    *,
    kind: str,
    severity: str,
    title: str,
    description: str,
    source: str,
    file_path: Optional[str] = None,
) -> dict:
    fingerprint_source = f"{kind}:{severity}:{title}:{description}:{file_path or ''}:{source}"
    return {
        "id": hashlib.sha1(fingerprint_source.encode("utf-8")).hexdigest()[:12],
        "kind": kind,
        "severity": severity,
        "title": title,
        "description": description,
        "file_path": file_path,
        "source": source,
    }


def _dedupe_findings(findings: list[dict]) -> list[dict]:
    seen = set()
    results = []
    for finding in findings:
        if finding["id"] in seen:
            continue
        seen.add(finding["id"])
        results.append(finding)
    return results


def _severity_counts(findings: list[dict]) -> dict:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for finding in findings:
        severity = finding.get("severity", "info")
        counts[severity] = counts.get(severity, 0) + 1
    return counts


def _summary(score: int, counts: dict, findings: list[dict]) -> str:
    if not findings:
        return "暂未聚合到明显治理问题，可以继续接入更深层扫描器。"
    severe_count = counts.get("critical", 0) + counts.get("high", 0)
    if severe_count:
        return f"当前治理分 {score}，存在 {severe_count} 个高优先级问题，建议优先处理安全和关键质量风险。"
    return f"当前治理分 {score}，主要问题集中在中低优先级质量、依赖或架构改进项。"
