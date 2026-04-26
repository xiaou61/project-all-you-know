"use client";

import { FileCode2, GitBranch, Layers3, SearchCode } from "lucide-react";
import { useMemo, useState } from "react";
import type { UnderstandingReport, WikiCatalogSource } from "@/components/UnderstandingPanel";
import type { WikiVersion } from "@/lib/api";

type SourceExplorerPanelProps = {
  report: UnderstandingReport | null;
  wiki: WikiVersion | null;
  repositoryUrl: string;
  defaultBranch?: string | null;
};

export function SourceExplorerPanel({
  report,
  wiki,
  repositoryUrl,
  defaultBranch
}: SourceExplorerPanelProps) {
  const [query, setQuery] = useState("");
  const sources = useMemo(() => normalizeSources(report), [report]);
  const pages = useMemo(() => new Map((wiki?.pages ?? []).map((page) => [page.slug, page.title])), [wiki]);
  const mappedPageCount = useMemo(
    () => new Set(sources.flatMap((source) => source.pages ?? [])).size,
    [sources]
  );
  const filteredSources = useMemo(() => {
    const value = query.trim().toLowerCase();
    if (!value) {
      return sources;
    }
    return sources.filter((source) =>
      [source.path, source.kind, source.reason, ...(source.pages ?? [])].some((field) =>
        String(field ?? "").toLowerCase().includes(value)
      )
    );
  }, [query, sources]);

  if (!report) {
    return (
      <section className="panel empty-state">
        <h2>源码证据</h2>
        <p>分析完成后，这里会展示 Wiki 引用过的关键源码文件。</p>
      </section>
    );
  }

  return (
    <section className="panel source-explorer-panel">
      <div className="panel-header">
        <div className="panel-title-inline">
          <SearchCode size={16} />
          <h2>源码证据库</h2>
        </div>
        <span>{filteredSources.length}/{sources.length} 个文件</span>
      </div>

      <div className="source-explorer-toolbar">
        <label className="wiki-search">
          <SearchCode size={15} />
          <input
            aria-label="搜索源码证据"
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜索文件、页面、证据原因..."
            value={query}
          />
        </label>
        <div>
          <GitBranch size={14} />
          <span>{defaultBranch ?? "main"}</span>
        </div>
      </div>

      <div className="source-explorer-overview">
        <div>
          <strong>{sources.length}</strong>
          <span>源码证据</span>
        </div>
        <div>
          <strong>{mappedPageCount}</strong>
          <span>关联页面</span>
        </div>
        <div>
          <strong>{defaultBranch ?? "main"}</strong>
          <span>默认分支</span>
        </div>
      </div>

      <div className="source-map-grid">
        {filteredSources.length ? (
          filteredSources.slice(0, 80).map((source) => (
            <article className="source-map-row" key={`${source.kind}-${source.path}`}>
              <div className="source-map-icon">
                <FileCode2 size={16} />
              </div>
              <div>
                <a href={sourceUrl(repositoryUrl, defaultBranch, source.path)} rel="noreferrer" target="_blank">
                  {source.path}
                </a>
                <p>{source.reason ?? source.kind ?? "源码证据"}</p>
                {source.pages?.length ? (
                  <div className="source-page-links">
                    <Layers3 size={13} />
                    {source.pages.slice(0, 5).map((slug) => (
                      <span key={`${source.path}-${slug}`}>{pages.get(slug) ?? slug}</span>
                    ))}
                  </div>
                ) : null}
              </div>
              <span className="source-kind">{source.kind ?? "source"}</span>
            </article>
          ))
        ) : (
          <div className="empty-list">
            <strong>没有匹配的源码证据</strong>
            <p>换一个文件名、模块名或 Wiki 页面标题再试。</p>
          </div>
        )}
      </div>
    </section>
  );
}

function normalizeSources(report: UnderstandingReport | null): WikiCatalogSource[] {
  const catalogSources = report?.wiki_catalog?.source_index ?? [];
  if (catalogSources.length) {
    return dedupe(catalogSources);
  }
  return dedupe(report?.source_references ?? []);
}

function dedupe(sources: WikiCatalogSource[]): WikiCatalogSource[] {
  const seen = new Set<string>();
  const result: WikiCatalogSource[] = [];
  sources.forEach((source) => {
    if (!source.path || seen.has(source.path)) {
      return;
    }
    seen.add(source.path);
    result.push(source);
  });
  return result;
}

function sourceUrl(repositoryUrl: string, branch: string | null | undefined, path: string | undefined) {
  if (!path) {
    return repositoryUrl;
  }
  const normalizedBase = repositoryUrl.replace(/\/$/, "");
  return `${normalizedBase}/blob/${encodeURIComponent(branch ?? "main")}/${path}`;
}
