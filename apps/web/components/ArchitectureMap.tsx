import { GitBranch, Layers3, Route, SearchCode } from "lucide-react";

type ArchitectureReport = {
  style?: string;
  summary?: {
    component_count?: number;
    layer_count?: number;
    flow_count?: number;
    module_count?: number;
  };
  analysis_passes?: { name?: string; title?: string; result?: string }[];
  components?: {
    name: string;
    kind?: string;
    description?: string;
    files?: string[];
    signals?: string[];
    importance?: string;
  }[];
  layers?: {
    key?: string;
    title?: string;
    description?: string;
    files?: string[];
    components?: string[];
  }[];
  data_flow?: {
    from?: string;
    to?: string;
    description?: string;
    confidence?: string;
    evidence?: string[];
  }[];
  deep_dive_questions?: string[];
  reading_strategy?: { step?: string; focus?: string; files?: string[] }[];
};

export function ArchitectureMap({ report }: { report: ArchitectureReport | null }) {
  if (!report) {
    return null;
  }

  const components = report.components ?? [];
  const flows = report.data_flow ?? [];
  const layers = report.layers ?? [];
  const passes = report.analysis_passes ?? [];

  return (
    <section className="panel architecture-workbench">
      <div className="panel-header architecture-header">
        <div className="panel-title-inline">
          <SearchCode size={16} />
          <h2>Codebase Map</h2>
        </div>
        <span>{report.style ?? "unknown architecture"}</span>
      </div>

      <div className="architecture-metrics">
        <Metric label="组件" value={report.summary?.component_count ?? components.length} />
        <Metric label="分层" value={report.summary?.layer_count ?? layers.length} />
        <Metric label="流程" value={report.summary?.flow_count ?? flows.length} />
        <Metric label="模块" value={report.summary?.module_count ?? 0} />
      </div>

      {passes.length ? (
        <div className="analysis-pass-strip">
          {passes.map((item, index) => (
            <div className="analysis-pass" key={`${item.name ?? item.title}-${index}`}>
              <span>{String(index + 1).padStart(2, "0")}</span>
              <strong>{item.title ?? item.name}</strong>
              <p>{item.result}</p>
            </div>
          ))}
        </div>
      ) : null}

      <div className="architecture-canvas">
        {components.length ? (
          components.map((component) => (
            <div className={`architecture-node importance-${component.importance ?? "medium"}`} key={component.name}>
              <div>
                <span>{component.kind ?? "component"}</span>
                <strong>{component.name}</strong>
              </div>
              <p>{component.description ?? "暂无描述"}</p>
              {component.files?.length ? (
                <div className="node-files">
                  {component.files.slice(0, 4).map((file) => (
                    <code key={file}>{file}</code>
                  ))}
                </div>
              ) : null}
            </div>
          ))
        ) : (
          <p className="muted">暂未识别明确组件。</p>
        )}
      </div>

      <div className="architecture-detail-grid">
        <div>
          <div className="mini-section-title">
            <Layers3 size={15} />
            <span>分层视角</span>
          </div>
          <div className="layer-stack">
            {layers.length ? (
              layers.map((layer) => (
                <div className="layer-row" key={layer.key ?? layer.title}>
                  <strong>{layer.title ?? layer.key}</strong>
                  <p>{layer.description}</p>
                  <div className="inline-code-list">
                    {(layer.files ?? []).slice(0, 4).map((file) => (
                      <code key={file}>{file}</code>
                    ))}
                  </div>
                </div>
              ))
            ) : (
              <p className="muted">暂无分层证据。</p>
            )}
          </div>
        </div>

        <div>
          <div className="mini-section-title">
            <Route size={15} />
            <span>数据流</span>
          </div>
          <div className="flow-stack">
            {flows.length ? (
              flows.map((flow, index) => (
                <div className="flow-row" key={`${flow.from}-${flow.to}-${index}`}>
                  <strong>
                    {flow.from ?? "unknown"} {"->"} {flow.to ?? "unknown"}
                  </strong>
                  <p>{flow.description}</p>
                  <span>{flow.confidence ?? "medium"} confidence</span>
                </div>
              ))
            ) : (
              <p className="muted">暂无数据流证据。</p>
            )}
          </div>
        </div>
      </div>

      {report.deep_dive_questions?.length ? (
        <div className="question-bank">
          <div className="mini-section-title">
            <GitBranch size={15} />
            <span>建议追问</span>
          </div>
          {report.deep_dive_questions.slice(0, 5).map((question) => (
            <p key={question}>{question}</p>
          ))}
        </div>
      ) : null}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="architecture-metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
