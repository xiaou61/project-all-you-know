"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  BookOpen,
  ExternalLink,
  Files,
  GitBranch,
  GitCommit,
  Gauge,
  Layers3,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Trash2
} from "lucide-react";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { ArchitectureMap } from "@/components/ArchitectureMap";
import { ArtifactPanel } from "@/components/ArtifactPanel";
import { ChatPanel } from "@/components/ChatPanel";
import { SourceExplorerPanel } from "@/components/SourceExplorerPanel";
import { StatusPill } from "@/components/StatusPill";
import { UnderstandingPanel, type SuggestedQuestion, type UnderstandingReport } from "@/components/UnderstandingPanel";
import { WikiPanel } from "@/components/WikiPanel";
import { deleteRepository, getRepository, refreshRepository, type RepositoryDetail } from "@/lib/api";

type WorkbenchView = "overview" | "wiki" | "architecture" | "sources" | "risks" | "artifacts";

export default function RepositoryPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [token, setToken] = useState("");
  const [repository, setRepository] = useState<RepositoryDetail | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [chatDraft, setChatDraft] = useState<{ id: number; prompt: string } | null>(null);
  const [activeView, setActiveView] = useState<WorkbenchView>("wiki");

  const load = useCallback(async (nextToken = token, showLoading = true) => {
    if (showLoading) {
      setLoading(true);
    }
    setError("");
    try {
      setRepository(await getRepository(nextToken, params.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      if (showLoading) {
        setLoading(false);
      }
    }
  }, [params.id, token]);

  useEffect(() => {
    const storedToken = localStorage.getItem("codeintel.token") ?? "";
    if (!storedToken) {
      router.push("/");
      return;
    }
    setToken(storedToken);
    void load(storedToken);
  }, [load, router]);

  const shouldPoll =
    repository?.latest_job?.status === "queued" ||
    repository?.latest_job?.status === "running" ||
    repository?.analysis_status === "queued" ||
    repository?.analysis_status === "running";
  const projectDocument =
    repository?.artifacts.find((artifact) => artifact.artifact_type === "project_document") ?? null;
  const architectureArtifact =
    repository?.artifacts.find((artifact) => artifact.artifact_type === "architecture_report") ?? null;
  const insightArtifact =
    repository?.artifacts.find((artifact) => artifact.artifact_type === "insight_report") ?? null;
  const understandingArtifact =
    repository?.artifacts.find((artifact) => artifact.artifact_type === "understanding_report") ?? null;
  const understandingReport = (understandingArtifact?.content as UnderstandingReport | undefined) ?? null;
  const suggestedQuestions = extractSuggestedQuestions(understandingArtifact?.content ?? null);
  const qualityArtifact =
    repository?.artifacts.find((artifact) => artifact.artifact_type === "quality_report") ?? null;
  const securityArtifact =
    repository?.artifacts.find((artifact) => artifact.artifact_type === "security_report") ?? null;
  const evidenceArtifacts =
    repository?.artifacts.filter(
      (artifact) => !["project_document", "architecture_report", "understanding_report"].includes(artifact.artifact_type)
    ) ?? [];
  const wikiPageCount = repository?.wiki_version?.page_count ?? 0;
  const sourceFileCount = understandingReport?.wiki_catalog?.stats?.source_file_count ?? 0;

  useEffect(() => {
    if (!token || !shouldPoll) {
      return;
    }
    const timer = window.setInterval(() => {
      void load(token, false);
    }, 3000);
    return () => window.clearInterval(timer);
  }, [token, shouldPoll, load]);

  async function refresh(force_rebuild = false) {
    if (!token) {
      return;
    }
    setRefreshing(true);
    setError("");
    try {
      await refreshRepository(token, params.id, force_rebuild);
      await load(token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "更新失败");
    } finally {
      setRefreshing(false);
    }
  }

  async function removeRepository() {
    if (!token || !repository) {
      return;
    }
    const confirmed = window.confirm(`确定删除 ${repository.owner}/${repository.name} 吗？`);
    if (!confirmed) {
      return;
    }
    setDeleting(true);
    setError("");
    try {
      await deleteRepository(token, repository.id);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <Link href="/">Code Intelligence</Link>
          <span>项目详情</span>
        </div>
        <button className="ghost-button" onClick={() => void load()} type="button">
          重新加载
        </button>
      </header>

      {error ? <p className="form-error">{error}</p> : null}
      {loading && !repository ? <section className="panel">正在加载项目...</section> : null}
      {repository ? (
        <div className="repo-detail-layout">
          <section className="repo-hero">
            <div className="repo-hero-main">
              <div className="repo-eyebrow">
                <BookOpen size={15} />
                <span>仓库知识库</span>
                <StatusPill status={repository.analysis_status} />
              </div>
              <div className="repo-title-line">
                <h1>{repository.owner}/{repository.name}</h1>
                <a className="ghost-button compact-button" href={repository.url} rel="noreferrer" target="_blank">
                  <ExternalLink size={15} />
                  <span>GitHub</span>
                </a>
              </div>
              <p>
                {projectDocument?.content.summary
                  ? String(projectDocument.content.summary)
                  : "正在把仓库结构、架构、模块、接口、质量与安全信号整理为可阅读的项目知识库。"}
              </p>
              <div className="repo-meta-strip">
                <span><GitBranch size={14} />{repository.default_branch ?? "未知分支"}</span>
                <span><GitCommit size={14} />{repository.last_commit_sha?.slice(0, 12) ?? "暂无 commit"}</span>
                <span>{wikiPageCount} 个 Wiki 页面</span>
                <span>{sourceFileCount} 个源码证据</span>
                <span>更新于 {formatDate(repository.last_wiki_published_at ?? repository.last_analyzed_at)}</span>
              </div>
            </div>
            <div className="repo-hero-side">
              <button className="ghost-button compact-button" onClick={() => void load()} type="button">
                <RefreshCw size={15} />
                <span>重新加载</span>
              </button>
              <button
                className="icon-button danger compact-button"
                disabled={deleting}
                onClick={() => void removeRepository()}
                type="button"
              >
                <Trash2 size={16} />
                <span>{deleting ? "删除中" : "删除仓库"}</span>
              </button>
            </div>
          </section>

          <section className="wiki-stat-grid">
            <Metric label="最近拉取" value={formatDate(repository.last_fetched_at)} />
            <Metric label="最近分析" value={formatDate(repository.last_analyzed_at)} />
            <Metric label="Wiki 更新" value={formatDate(repository.last_wiki_published_at)} />
            <Metric label="分支" value={repository.default_branch ?? "未知"} />
            <Metric label="Wiki 页数" value={String(wikiPageCount)} />
            <Metric label="分析产物" value={String(repository.artifacts.length)} />
          </section>

          <section className="knowledge-shell">
            <nav className="workspace-nav" aria-label="知识库视图">
              <WorkbenchTab active={activeView === "wiki"} count={wikiPageCount} icon={<BookOpen size={15} />} label="文档" onClick={() => setActiveView("wiki")} />
              <WorkbenchTab active={activeView === "overview"} count={wikiPageCount} icon={<Gauge size={15} />} label="总览" onClick={() => setActiveView("overview")} />
              <WorkbenchTab active={activeView === "architecture"} count={architectureArtifact ? 1 : 0} icon={<Layers3 size={15} />} label="架构" onClick={() => setActiveView("architecture")} />
              <WorkbenchTab active={activeView === "sources"} count={sourceFileCount} icon={<Files size={15} />} label="源码" onClick={() => setActiveView("sources")} />
              <WorkbenchTab active={activeView === "risks"} count={[insightArtifact, qualityArtifact, securityArtifact].filter(Boolean).length} icon={<ShieldAlert size={15} />} label="风险" onClick={() => setActiveView("risks")} />
              <WorkbenchTab active={activeView === "artifacts"} count={evidenceArtifacts.length} icon={<Sparkles size={15} />} label="产物" onClick={() => setActiveView("artifacts")} />
            </nav>

            <section className="workspace-main">
              {activeView === "overview" ? (
                <>
                  <UnderstandingPanel
                    onAsk={(prompt) => setChatDraft({ id: Date.now(), prompt })}
                    report={understandingReport}
                  />
                  {projectDocument ? <ArtifactPanel artifact={projectDocument} /> : null}
                </>
              ) : null}

              {activeView === "wiki" ? (
                <WikiPanel
                  catalog={understandingReport?.wiki_catalog}
                  defaultBranch={repository.default_branch}
                  repositoryUrl={repository.url}
                  wiki={repository.wiki_version}
                />
              ) : null}

              {activeView === "architecture" ? (
                <ArchitectureMap report={architectureArtifact?.content ?? null} />
              ) : null}

              {activeView === "sources" ? (
                <SourceExplorerPanel
                  defaultBranch={repository.default_branch}
                  repositoryUrl={repository.url}
                  report={understandingReport}
                  wiki={repository.wiki_version}
                />
              ) : null}

              {activeView === "risks" ? (
                <section className="analysis-evidence">
                  <div className="section-title-row">
                    <h2>风险与治理</h2>
                    <span>质量、安全、综合洞察</span>
                  </div>
                  {insightArtifact ? <ArtifactPanel artifact={insightArtifact} /> : null}
                  {qualityArtifact ? <ArtifactPanel artifact={qualityArtifact} /> : null}
                  {securityArtifact ? <ArtifactPanel artifact={securityArtifact} /> : null}
                </section>
              ) : null}

              {activeView === "artifacts" ? (
                evidenceArtifacts.length ? (
                  <section className="analysis-evidence">
                    <div className="section-title-row">
                      <h2>原始分析证据</h2>
                      <span>{evidenceArtifacts.length} 个 artifact</span>
                    </div>
                    {evidenceArtifacts.map((artifact) => (
                      <ArtifactPanel artifact={artifact} key={artifact.id} />
                    ))}
                  </section>
                ) : (
                  <section className="panel empty-state">
                    <h2>等待分析结果</h2>
                    <p>后台任务完成后，这里会显示项目 Wiki、技术栈、质量报告和安全提示。</p>
                  </section>
                )
              ) : null}
            </section>

            <aside className="workspace-aside">
              <section className="panel">
                <div className="panel-header">
                  <h2>分析任务</h2>
                  <span>{stageLabel(repository.latest_job?.stage)}</span>
                </div>
                {repository.latest_job ? <StatusPill status={repository.latest_job.status} /> : null}
                {repository.latest_job?.error_message ? (
                  <p className="form-error">{repository.latest_job.error_message}</p>
                ) : null}
                <div className="button-stack">
                  <button className="icon-button primary" disabled={refreshing} onClick={() => void refresh(false)} type="button">
                    <RefreshCw size={16} />
                    <span>{refreshing ? "更新中" : "手动更新"}</span>
                  </button>
                  <button className="ghost-button" disabled={refreshing} onClick={() => void refresh(true)} type="button">
                    强制重建分析
                  </button>
                </div>
              </section>
              {token ? (
                <ChatPanel
                  questionDraft={chatDraft}
                  repositoryId={repository.id}
                  suggestedQuestions={suggestedQuestions}
                  token={token}
                />
              ) : null}
            </aside>
          </section>
        </div>
      ) : null}
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function WorkbenchTab({
  active,
  count,
  icon,
  label,
  onClick
}: {
  active: boolean;
  count: number;
  icon: ReactNode;
  label: string;
  onClick: () => void;
}) {
  return (
    <button className={active ? "active" : ""} onClick={onClick} type="button">
      {icon}
      <span>{label}</span>
      <em>{count}</em>
    </button>
  );
}

function formatDate(value: string | null) {
  if (!value) {
    return "暂无";
  }
  return new Date(value).toLocaleString();
}

function stageLabel(stage?: string | null) {
  if (!stage) {
    return "暂无任务";
  }
  const labels: Record<string, string> = {
    artifacts_ready: "产物已生成",
    architecture_inferred: "架构推断完成",
    completed: "完成",
    commit_unchanged: "代码无变化",
    dependency_graph_built: "依赖图完成",
    fetched: "仓库已拉取",
    indexed: "索引完成",
    inventoried: "文件清单完成",
    quality_checked: "质量检查完成",
    queued: "排队中",
    security_checked: "安全检查完成",
    stack_detected: "技术栈识别完成",
    starting: "准备中",
    wiki_built: "Wiki 已生成"
  };
  return labels[stage] ?? stage;
}

function extractSuggestedQuestions(content: Record<string, unknown> | null): SuggestedQuestion[] {
  const rawQuestions = content?.suggested_questions;
  if (!Array.isArray(rawQuestions)) {
    return [];
  }
  return rawQuestions.reduce<SuggestedQuestion[]>((questions, item) => {
    if (!item || typeof item !== "object") {
      return questions;
    }
    const record = item as Record<string, unknown>;
    const prompt = String(record.prompt ?? "");
    if (!prompt) {
      return questions;
    }
    questions.push({
      prompt,
      category: record.category ? String(record.category) : undefined,
      source: record.source ? String(record.source) : undefined
    });
    return questions;
  }, []);
}
