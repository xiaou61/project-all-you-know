import { FileSearch, Gauge, ListChecks, MessageSquareText, ShieldCheck } from "lucide-react";
import type { CSSProperties } from "react";

type Coverage = {
  understanding_score?: number;
  scan_coverage_percent?: number;
  context_coverage_percent?: number;
  evidence_coverage_percent?: number;
  scanned_files?: number;
  text_files?: number;
  indexed_files?: number;
  indexed_chunks?: number;
  skipped_files?: number;
  ignored_files?: number;
  blocked_files?: number;
  skipped_reasons?: Record<string, number>;
};

type WikiPlanItem = {
  slug?: string;
  title?: string;
  goal?: string;
  evidence?: string[];
  source_files?: SourceFile[];
  confidence?: string;
};

type SourceReference = {
  path?: string;
  kind?: string;
  reason?: string;
};

export type SourceFile = {
  path?: string;
  kind?: string;
  reason?: string;
};

export type WikiCatalogSection = {
  id: string;
  title: string;
  description?: string;
  pages: string[];
};

export type WikiCatalogPage = WikiPlanItem & {
  section_id?: string;
  importance?: "high" | "medium" | "low" | string;
  related_pages?: string[];
};

export type WikiCatalogSource = SourceReference & {
  pages?: string[];
};

export type WikiCatalog = {
  schema_version?: string;
  root_sections?: WikiCatalogSection[];
  page_index?: Record<string, WikiCatalogPage>;
  source_index?: WikiCatalogSource[];
  stats?: {
    section_count?: number;
    page_count?: number;
    source_file_count?: number;
  };
};

export type SuggestedQuestion = {
  prompt: string;
  category?: string;
  source?: string;
};

export type UnderstandingReport = {
  summary?: string;
  generation_mode?: string;
  coverage?: Coverage;
  wiki_plan?: WikiPlanItem[];
  wiki_catalog?: WikiCatalog;
  source_references?: SourceReference[];
  suggested_questions?: SuggestedQuestion[];
  limitations?: string[];
};

export function UnderstandingPanel({
  report,
  onAsk
}: {
  report: UnderstandingReport | null;
  onAsk?: (question: string) => void;
}) {
  if (!report) {
    return null;
  }

  const coverage = report.coverage ?? {};
  const score = coverage.understanding_score ?? 0;
  const wikiPlan = report.wiki_plan ?? [];
  const sourceReferences = report.source_references ?? [];
  const questions = report.suggested_questions ?? [];

  return (
    <section className="panel understanding-panel">
      <div className="panel-header">
        <div className="panel-title-inline">
          <Gauge size={16} />
          <h2>理解仪表盘</h2>
        </div>
        <span>{report.generation_mode === "ai" ? "AI 生成" : "规则兜底"}</span>
      </div>

      <div className="understanding-hero">
        <div className="score-ring" style={{ "--score": `${score}%` } as CSSProperties & Record<"--score", string>}>
          <strong>{score}</strong>
          <span>理解度</span>
        </div>
        <div>
          <p>{report.summary ?? "当前仓库理解报告已生成。"}</p>
          <div className="coverage-bars">
            <CoverageBar label="扫描覆盖" value={coverage.scan_coverage_percent ?? 0} />
            <CoverageBar label="AI 上下文" value={coverage.context_coverage_percent ?? 0} />
            <CoverageBar label="证据覆盖" value={coverage.evidence_coverage_percent ?? 0} />
          </div>
        </div>
      </div>

      <div className="understanding-metrics">
        <Metric label="扫描文件" value={coverage.scanned_files ?? 0} />
        <Metric label="索引文件" value={coverage.indexed_files ?? 0} />
        <Metric label="上下文块" value={coverage.indexed_chunks ?? 0} />
        <Metric label="忽略文件" value={coverage.ignored_files ?? coverage.skipped_files ?? 0} />
      </div>

      <div className="understanding-grid">
        <section>
          <div className="mini-section-title">
            <ListChecks size={15} />
            <span>Wiki 生成计划</span>
          </div>
          <div className="wiki-plan-list">
            {wikiPlan.slice(0, 8).map((item) => (
              <div className="wiki-plan-row" key={item.slug ?? item.title}>
                <div>
                  <strong>{item.title ?? item.slug}</strong>
                  <span className={`confidence confidence-${item.confidence ?? "medium"}`}>
                    {item.confidence ?? "medium"}
                  </span>
                </div>
                <p>{item.goal}</p>
                {item.evidence?.length ? (
                  <div className="inline-code-list">
                    {item.evidence.slice(0, 4).map((source) => (
                      <code key={source}>{source}</code>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        </section>

        <section>
          <div className="mini-section-title">
            <FileSearch size={15} />
            <span>关键源码证据</span>
          </div>
          <div className="source-reference-list">
            {sourceReferences.slice(0, 10).map((item) => (
              <div className="source-reference-row" key={`${item.kind}-${item.path}`}>
                <code>{item.path}</code>
                <p>{item.kind} · {item.reason}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {questions.length ? (
        <div className="suggested-question-panel">
          <div className="mini-section-title">
            <MessageSquareText size={15} />
            <span>可以继续问 AI</span>
          </div>
          <div className="question-chip-list">
            {questions.slice(0, 8).map((question) => (
              <button
                className="question-chip"
                key={question.prompt}
                onClick={() => onAsk?.(question.prompt)}
                type="button"
              >
                <span>{question.category ?? "追问"}</span>
                {question.prompt}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      {report.limitations?.length ? (
        <div className="limitation-strip">
          <ShieldCheck size={15} />
          <div>
            {report.limitations.map((item) => (
              <p key={item}>{item}</p>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}

function CoverageBar({ label, value }: { label: string; value: number }) {
  const safeValue = Math.max(0, Math.min(100, value));
  return (
    <div className="coverage-bar">
      <div>
        <span>{label}</span>
        <strong>{safeValue}%</strong>
      </div>
      <i>
        <b style={{ width: `${safeValue}%` }} />
      </i>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="metric tiny">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
