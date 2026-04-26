import type { Artifact } from "@/lib/api";
import { ArchitectureMap } from "@/components/ArchitectureMap";
import { MarkdownLite } from "@/components/WikiPanel";

const TITLES: Record<string, string> = {
  project_document: "项目说明文档",
  file_inventory: "文件清单",
  architecture_report: "架构报告",
  api_surface: "API 面",
  dependency_graph: "依赖图",
  insight_report: "治理洞察",
  project_guide: "项目指南",
  understanding_report: "理解报告",
  quality_report: "代码质量",
  security_report: "安全提示",
  symbol_index: "符号索引",
  stack_report: "技术栈"
};

export function ArtifactPanel({ artifact }: { artifact: Artifact }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>{artifact.title ?? TITLES[artifact.artifact_type] ?? artifact.artifact_type}</h2>
        <span>{artifact.schema_version} · {new Date(artifact.created_at).toLocaleString()}</span>
      </div>
      <ArtifactContent artifact={artifact} />
    </section>
  );
}

function ArtifactContent({ artifact }: { artifact: Artifact }) {
  if (artifact.artifact_type === "project_document") {
    const content = artifact.content as {
      body?: string;
      summary?: string;
      generation_mode?: string;
    };
    return (
      <div className="artifact-body document-artifact">
        {content.summary ? <p className="document-summary">{content.summary}</p> : null}
        <MarkdownLite body={content.body ?? "暂无项目说明文档。"} />
        {content.generation_mode ? <code>generation: {content.generation_mode}</code> : null}
      </div>
    );
  }

  if (artifact.artifact_type === "project_guide") {
    const content = artifact.content as {
      summary?: string;
      frameworks?: string[];
      entrypoints?: string[];
      recommended_reading?: string[];
    };
    return (
      <div className="artifact-body">
        <p>{content.summary}</p>
        <KeyValue label="框架" value={(content.frameworks ?? []).join("、") || "暂未识别"} />
        <KeyValue label="入口文件" value={(content.entrypoints ?? []).join("、") || "暂未识别"} />
        <FileList files={content.recommended_reading ?? []} />
      </div>
    );
  }

  if (artifact.artifact_type === "quality_report") {
    const content = artifact.content as {
      score?: number;
      issues?: { title: string; description: string; severity: string; file_path?: string }[];
    };
    return (
      <div className="artifact-body">
        <KeyValue label="质量分" value={String(content.score ?? "未知")} />
        <IssueList issues={content.issues ?? []} />
      </div>
    );
  }

  if (artifact.artifact_type === "insight_report") {
    const content = artifact.content as {
      score?: number;
      summary?: string;
      counts?: Record<string, number>;
      findings?: {
        id: string;
        kind: string;
        severity: string;
        title: string;
        description: string;
        file_path?: string | null;
        source: string;
      }[];
    };
    const counts = content.counts ?? {};
    return (
      <div className="artifact-body">
        <div className="insight-score">
          <strong>{content.score ?? 0}</strong>
          <div>
            <span>治理分</span>
            <p>{content.summary}</p>
          </div>
        </div>
        <div className="mini-metrics">
          <MetricTiny label="Critical" value={counts.critical ?? 0} />
          <MetricTiny label="High" value={counts.high ?? 0} />
          <MetricTiny label="Medium" value={counts.medium ?? 0} />
        </div>
        <IssueList issues={content.findings ?? []} emptyText="暂无聚合治理问题" />
      </div>
    );
  }

  if (artifact.artifact_type === "architecture_report") {
    const content = artifact.content as {
      style?: string;
      components?: { name: string; kind: string; description: string }[];
      data_flow?: { from: string; to: string; description: string }[];
      risk_summary?: { title: string; severity: string; description: string; file_path?: string }[];
      extension_points?: { name: string; description: string }[];
    };
    return (
      <div className="artifact-body">
        <ArchitectureMap report={content} />
        <KeyValue label="架构类型" value={content.style ?? "未知"} />
        <CompactList
          title="组件"
          items={(content.components ?? []).map((item) => ({
            title: `${item.name} · ${item.kind}`,
            description: item.description
          }))}
        />
        <CompactList
          title="数据流"
          items={(content.data_flow ?? []).map((item) => ({
            title: `${item.from} -> ${item.to}`,
            description: item.description
          }))}
        />
        <IssueList issues={content.risk_summary ?? []} emptyText="暂无明显架构风险" />
        <CompactList
          title="扩展点"
          items={(content.extension_points ?? []).map((item) => ({
            title: item.name,
            description: item.description
          }))}
        />
      </div>
    );
  }

  if (artifact.artifact_type === "dependency_graph") {
    const content = artifact.content as {
      summary?: {
        external_dependency_count?: number;
        internal_edge_count?: number;
        module_count?: number;
      };
      external_dependencies?: { name: string; ecosystem: string; version?: string | null; source: string }[];
      hotspots?: { file_path: string; outgoing_edges: number }[];
    };
    return (
      <div className="artifact-body">
        <div className="mini-metrics">
          <MetricTiny label="外部依赖" value={content.summary?.external_dependency_count ?? 0} />
          <MetricTiny label="内部边" value={content.summary?.internal_edge_count ?? 0} />
          <MetricTiny label="模块数" value={content.summary?.module_count ?? 0} />
        </div>
        <CompactList
          title="主要外部依赖"
          items={(content.external_dependencies ?? []).slice(0, 12).map((item) => ({
            title: `${item.name}${item.version ? ` ${item.version}` : ""}`,
            description: `${item.ecosystem} · ${item.source}`
          }))}
          emptyText="暂未识别外部依赖"
        />
        <CompactList
          title="依赖热点文件"
          items={(content.hotspots ?? []).slice(0, 8).map((item) => ({
            title: item.file_path,
            description: `${item.outgoing_edges} 条出边`
          }))}
          emptyText="暂未识别依赖热点"
        />
      </div>
    );
  }

  if (artifact.artifact_type === "security_report") {
    const content = artifact.content as {
      findings?: { title: string; description: string; severity: string; file_path?: string }[];
    };
    return (
      <div className="artifact-body">
        <IssueList issues={content.findings ?? []} emptyText="暂未发现基础安全规则命中" />
      </div>
    );
  }

  if (artifact.artifact_type === "symbol_index") {
    const content = artifact.content as {
      summary?: { symbol_count?: number; api_route_count?: number; module_count?: number };
      symbols?: { name: string; kind: string; file_path: string; line: number; language: string }[];
      modules?: { name: string; symbol_count: number; kinds: Record<string, number> }[];
    };
    return (
      <div className="artifact-body">
        <div className="mini-metrics">
          <MetricTiny label="符号" value={content.summary?.symbol_count ?? 0} />
          <MetricTiny label="API" value={content.summary?.api_route_count ?? 0} />
          <MetricTiny label="模块" value={content.summary?.module_count ?? 0} />
        </div>
        <CompactList
          title="符号最多的模块"
          items={(content.modules ?? []).slice(0, 8).map((item) => ({
            title: item.name,
            description: `${item.symbol_count} 个符号 · ${Object.entries(item.kinds)
              .map(([kind, count]) => `${kind}:${count}`)
              .join(" ")}`
          }))}
          emptyText="暂未识别模块符号"
        />
        <CompactList
          title="核心符号"
          items={(content.symbols ?? []).slice(0, 16).map((item) => ({
            title: `${item.name} · ${item.kind}`,
            description: `${item.file_path}:${item.line} · ${item.language}`
          }))}
          emptyText="暂未识别符号"
        />
      </div>
    );
  }

  if (artifact.artifact_type === "api_surface") {
    const content = artifact.content as {
      routes?: {
        framework: string;
        method: string;
        path: string;
        file_path: string;
        line: number;
        handler_hint?: string | null;
      }[];
    };
    return (
      <div className="artifact-body">
        <CompactList
          title="接口和路由"
          items={(content.routes ?? []).map((item) => ({
            title: `${item.method} ${item.path}`,
            description: `${item.framework} · ${item.file_path}:${item.line}${
              item.handler_hint ? ` · ${item.handler_hint}` : ""
            }`
          }))}
          emptyText="暂未识别 API 路由"
        />
      </div>
    );
  }

  return <pre className="json-block">{JSON.stringify(artifact.content, null, 2)}</pre>;
}

function MetricTiny({ label, value }: { label: string; value: number }) {
  return (
    <div className="metric tiny">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function KeyValue({ label, value }: { label: string; value: string }) {
  return (
    <div className="kv-row">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function FileList({ files }: { files: string[] }) {
  if (!files.length) {
    return null;
  }
  return (
    <div className="file-list">
      <span>推荐阅读</span>
      {files.map((file) => (
        <code key={file}>{file}</code>
      ))}
    </div>
  );
}

function CompactList({
  title,
  items,
  emptyText = "暂无数据"
}: {
  title: string;
  items: { title: string; description: string }[];
  emptyText?: string;
}) {
  return (
    <div className="compact-list">
      <span>{title}</span>
      {items.length ? (
        items.map((item) => (
          <div className="compact-row" key={`${item.title}-${item.description}`}>
            <strong>{item.title}</strong>
            <p>{item.description}</p>
          </div>
        ))
      ) : (
        <p className="muted">{emptyText}</p>
      )}
    </div>
  );
}

function IssueList({
  issues,
  emptyText = "暂无问题"
}: {
  issues: { title: string; description: string; severity: string; file_path?: string | null; source?: string; kind?: string }[];
  emptyText?: string;
}) {
  if (!issues.length) {
    return <p className="muted">{emptyText}</p>;
  }

  return (
    <div className="issue-list">
      {issues.map((issue, index) => (
        <div className="issue-row" key={`${issue.title}-${index}`}>
          <span className={`severity severity-${issue.severity}`}>{issue.severity}</span>
          <div>
            <strong>{issue.title}</strong>
            <p>{issue.description}</p>
            {issue.file_path ? <code>{issue.file_path}</code> : null}
            {issue.source ? <code>{issue.kind ? `${issue.kind} · ` : ""}{issue.source}</code> : null}
          </div>
        </div>
      ))}
    </div>
  );
}
