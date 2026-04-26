"use client";

import {
  BookOpen,
  ChevronDown,
  ChevronRight,
  FileCode2,
  FileText,
  Link2,
  Search
} from "lucide-react";
import type { ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";
import type { SourceFile, WikiCatalog, WikiCatalogSection } from "@/components/UnderstandingPanel";
import type { WikiPage, WikiVersion } from "@/lib/api";

type WikiPanelProps = {
  wiki: WikiVersion | null;
  catalog?: WikiCatalog | null;
};

export function WikiPanel({ wiki, catalog }: WikiPanelProps) {
  const pages = useMemo(
    () => [...(wiki?.pages ?? [])].sort((left, right) => left.order_index - right.order_index),
    [wiki]
  );
  const [activeSlug, setActiveSlug] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const sections = useMemo(() => buildSections(catalog, pages), [catalog, pages]);
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set());

  useEffect(() => {
    setExpandedSections(new Set(sections.map((section) => section.id)));
  }, [sections]);

  const filteredPages = useMemo(() => {
    const value = query.trim().toLowerCase();
    if (!value) {
      return pages;
    }
    return pages.filter((page) =>
      [page.title, page.summary, page.page_type, page.body].some((field) =>
        String(field ?? "").toLowerCase().includes(value)
      )
    );
  }, [pages, query]);

  const activePage = pages.find((page) => page.slug === activeSlug) ?? filteredPages[0] ?? pages[0];
  const activeCatalogPage = activePage ? catalog?.page_index?.[activePage.slug] : undefined;
  const activeSources = activeCatalogPage?.source_files?.length
    ? activeCatalogPage.source_files
    : extractSourceFiles(activePage);
  const readerBody = useMemo(() => normalizeWikiBodyForReader(activePage?.body ?? ""), [activePage]);
  const headings = useMemo(() => extractHeadings(readerBody), [readerBody]);

  if (!wiki || !pages.length || !activePage) {
    return (
      <section className="panel empty-state">
        <div className="panel-header">
          <h2>项目 Wiki</h2>
          <span>等待生成</span>
        </div>
        <p>后台分析完成后，这里会生成项目总览、架构、启动方式、接口、质量和安全页面。</p>
      </section>
    );
  }

  function toggleSection(sectionId: string) {
    setExpandedSections((current) => {
      const next = new Set(current);
      if (next.has(sectionId)) {
        next.delete(sectionId);
      } else {
        next.add(sectionId);
      }
      return next;
    });
  }

  return (
    <section className="panel wiki-panel">
      <div className="panel-header">
        <div className="panel-title-inline">
          <BookOpen size={16} />
          <h2>项目 Wiki</h2>
        </div>
        <span>{generatorLabel(wiki.generator)} · {wiki.page_count} 页</span>
      </div>
      <div className="wiki-layout">
        <nav className="wiki-nav" aria-label="项目 Wiki 页面">
          <label className="wiki-search">
            <Search size={15} />
            <input
              aria-label="搜索 Wiki 页面"
              onChange={(event) => setQuery(event.target.value)}
              placeholder="搜索页面、模块、文件..."
              value={query}
            />
          </label>

          {query.trim() ? (
            <div className="wiki-nav-list">
              {filteredPages.map((page) => (
                <WikiNavButton
                  active={page.slug === activePage.slug}
                  catalog={catalog}
                  key={page.slug}
                  onClick={() => setActiveSlug(page.slug)}
                  page={page}
                />
              ))}
            </div>
          ) : (
            <div className="wiki-section-list">
              {sections.map((section) => {
                const sectionPages = section.pages
                  .map((slug) => pages.find((page) => page.slug === slug))
                  .filter(Boolean) as WikiPage[];
                const expanded = expandedSections.has(section.id);
                return (
                  <div className="wiki-section" key={section.id}>
                    <button
                      className="wiki-section-toggle"
                      onClick={() => toggleSection(section.id)}
                      type="button"
                    >
                      {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                      <span>{sectionLabel(section.title)}</span>
                      <em>{sectionPages.length}</em>
                    </button>
                    {section.description ? <p>{sectionDescription(section.description)}</p> : null}
                    {expanded ? (
                      <div className="wiki-nav-list wiki-section-pages">
                        {sectionPages.map((page) => (
                          <WikiNavButton
                            active={page.slug === activePage.slug}
                            catalog={catalog}
                            key={page.slug}
                            onClick={() => setActiveSlug(page.slug)}
                            page={page}
                          />
                        ))}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          )}
        </nav>

        <article className="wiki-document">
          <div className="wiki-document-header">
            <div>
              <span className={`importance-tag importance-${activeCatalogPage?.importance ?? "medium"}`}>
                {importanceLabel(activeCatalogPage?.importance)}
              </span>
              <h3>{activePage.title}</h3>
              {activePage.summary ? <p>{activePage.summary}</p> : null}
            </div>
            <span>{pageTypeLabel(activePage.page_type)}</span>
          </div>

          {activeSources.length ? (
            <div className="relevant-source-banner">
              <div>
                <FileCode2 size={15} />
                <strong>相关源码文件</strong>
              </div>
              <div>
                {activeSources.slice(0, 6).map((source) => (
                  <code key={`${activePage.slug}-${source.path}`}>{source.path}</code>
                ))}
              </div>
            </div>
          ) : null}

          <MarkdownLite body={readerBody} />

          {activeCatalogPage?.related_pages?.length ? (
            <div className="related-pages">
              <span>相关页面</span>
              <div>
                {activeCatalogPage.related_pages.map((slug) => {
                  const page = pages.find((item) => item.slug === slug);
                  if (!page) {
                    return null;
                  }
                  return (
                    <button key={slug} onClick={() => setActiveSlug(slug)} type="button">
                      <Link2 size={13} />
                      {page.title}
                    </button>
                  );
                })}
              </div>
            </div>
          ) : null}
        </article>

        <aside className="wiki-context">
          <div>
            <span>本页目录</span>
            {headings.length ? (
              headings.map((heading) => <p key={heading}>{heading}</p>)
            ) : (
              <p>暂无小节目录</p>
            )}
          </div>
          <div>
            <span>源码证据</span>
            {activeSources.length ? (
              activeSources.slice(0, 8).map((source) => (
                <div className="wiki-source-card" key={`${source.kind}-${source.path}`}>
                  <code>{source.path}</code>
                  <p>{source.reason ?? source.kind ?? "源码证据"}</p>
                </div>
              ))
            ) : (
              <p>暂无源码证据</p>
            )}
          </div>
          <div>
            <span>分析产物</span>
            {activePage.source_artifacts.length ? (
              activePage.source_artifacts
                .filter((source) => String(source.artifact_type ?? "") !== "source_files")
                .map((source, index) => (
                  <code key={`${String(source.artifact_type)}-side-${index}`}>
                    {String(source.artifact_type ?? "artifact")}
                  </code>
                ))
            ) : (
              <p>暂无证据</p>
            )}
          </div>
        </aside>
      </div>
    </section>
  );
}

function WikiNavButton({
  active,
  catalog,
  onClick,
  page
}: {
  active: boolean;
  catalog?: WikiCatalog | null;
  onClick: () => void;
  page: WikiPage;
}) {
  const catalogPage = catalog?.page_index?.[page.slug];
  const sourceCount = catalogPage?.source_files?.length ?? extractSourceFiles(page).length;
  return (
    <button className={active ? "active" : ""} onClick={onClick} type="button">
      <i className={`importance-dot importance-${catalogPage?.importance ?? "medium"}`} />
      <FileText size={15} />
      <span>{page.title}</span>
      {sourceCount ? <em>{sourceCount}</em> : null}
    </button>
  );
}

export function MarkdownLite({ body }: { body: string }) {
  const lines = body.split("\n");
  const blocks: ReactNode[] = [];
  let listItems: string[] = [];
  let orderedItems: string[] = [];
  let codeLines: string[] = [];
  let codeLanguage = "";

  function flushList() {
    if (listItems.length) {
      blocks.push(
        <ul key={`list-${blocks.length}`}>
          {listItems.map((item, index) => (
            <li key={`${item}-${index}`}>{renderInline(item)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
    if (orderedItems.length) {
      blocks.push(
        <ol key={`ordered-${blocks.length}`}>
          {orderedItems.map((item, index) => (
            <li key={`${item}-${index}`}>{renderInline(item)}</li>
          ))}
        </ol>
      );
      orderedItems = [];
    }
  }

  function flushCode() {
    blocks.push(
      <pre key={`code-${blocks.length}`}>
        <code data-language={codeLanguage}>{codeLines.join("\n")}</code>
      </pre>
    );
    codeLines = [];
    codeLanguage = "";
  }

  lines.forEach((line, index) => {
    const trimmed = line.trim();
    if (trimmed.startsWith("```")) {
      if (codeLanguage || codeLines.length) {
        flushCode();
      } else {
        flushList();
        codeLanguage = trimmed.slice(3).trim() || "text";
      }
      return;
    }
    if (codeLanguage || codeLines.length) {
      codeLines.push(line);
      return;
    }
    if (!trimmed) {
      flushList();
      return;
    }
    if (trimmed.startsWith("- ")) {
      orderedItems = [];
      listItems.push(trimmed.slice(2));
      return;
    }
    const orderedMatch = trimmed.match(/^\d+\.\s+(.*)$/);
    if (orderedMatch) {
      listItems = [];
      orderedItems.push(orderedMatch[1]);
      return;
    }
    flushList();
    if (trimmed.startsWith("# ")) {
      blocks.push(<h3 key={index}>{trimmed.slice(2)}</h3>);
      return;
    }
    if (trimmed.startsWith("## ")) {
      blocks.push(<h4 key={index}>{trimmed.slice(3)}</h4>);
      return;
    }
    if (trimmed.startsWith("### ")) {
      blocks.push(<h5 key={index}>{trimmed.slice(4)}</h5>);
      return;
    }
    blocks.push(<p key={index}>{renderInline(trimmed)}</p>);
  });
  flushList();
  if (codeLanguage || codeLines.length) {
    flushCode();
  }

  return <div className="markdown-lite">{blocks}</div>;
}

function buildSections(catalog: WikiCatalog | null | undefined, pages: WikiPage[]): WikiCatalogSection[] {
  if (catalog?.root_sections?.length) {
    return catalog.root_sections;
  }
  return [
    {
      id: "all",
      title: "全部页面",
      description: "当前 Wiki 页面列表",
      pages: pages.map((page) => page.slug)
    }
  ];
}

function extractSourceFiles(page?: WikiPage): SourceFile[] {
  if (!page) {
    return [];
  }
  return page.source_artifacts.reduce<SourceFile[]>((files, source) => {
    const rawFiles = source.files;
    if (!Array.isArray(rawFiles)) {
      return files;
    }
    rawFiles.forEach((item) => {
      if (!item || typeof item !== "object") {
        return;
      }
      const record = item as Record<string, unknown>;
      if (!record.path) {
        return;
      }
      files.push({
        path: String(record.path),
        kind: record.kind ? String(record.kind) : undefined,
        reason: record.reason ? String(record.reason) : undefined
      });
    });
    return files;
  }, []);
}

function renderInline(value: string) {
  const segments = value.split(/(`[^`]+`|\*\*[^*]+\*\*)/g).filter(Boolean);
  return segments.map((segment, index) => {
    if (segment.startsWith("`") && segment.endsWith("`")) {
      return <code key={`${segment}-${index}`}>{segment.slice(1, -1)}</code>;
    }
    if (segment.startsWith("**") && segment.endsWith("**")) {
      return <strong key={`${segment}-${index}`}>{segment.slice(2, -2)}</strong>;
    }
    return <span key={`${segment}-${index}`}>{segment}</span>;
  });
}

function extractHeadings(body: string) {
  return body
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.startsWith("## "))
    .map((line) => line.slice(3))
    .slice(0, 12);
}

function normalizeWikiBodyForReader(body: string) {
  const lines = body.split("\n");
  const output: string[] = [];
  let index = 0;
  if (lines[0]?.trim().startsWith("# ")) {
    index = 1;
  }
  while (index < lines.length) {
    const trimmed = lines[index].trim();
    if (trimmed === "## Relevant source files" || trimmed === "## 相关源码文件") {
      index += 1;
      while (index < lines.length) {
        const current = lines[index].trim();
        if (!current || current.startsWith("- ")) {
          index += 1;
          continue;
        }
        break;
      }
      continue;
    }
    output.push(lines[index]);
    index += 1;
  }
  return output.join("\n").trim();
}

function importanceLabel(value?: string) {
  if (value === "high") {
    return "高优先级";
  }
  if (value === "low") {
    return "低优先级";
  }
  return "中优先级";
}

function sectionLabel(value: string) {
  const labels: Record<string, string> = {
    "Start Here": "起步",
    Architecture: "架构",
    Implementation: "实现",
    Governance: "治理",
    "All Pages": "全部页面"
  };
  return labels[value] ?? value;
}

function sectionDescription(value: string) {
  const descriptions: Record<string, string> = {
    "Entry points and the first pages a new reader should open.": "新读者最先需要看的入口页面。",
    "System shape, major layers, data flow, and runtime boundaries.": "系统结构、主要分层、数据流和运行边界。",
    "Core modules, implementation details, and important source files.": "核心模块、实现细节和关键源码文件。",
    "Quality, security, operations, and maintainability notes.": "质量、安全、运维和可维护性说明。"
  };
  return descriptions[value] ?? value;
}

function generatorLabel(value: string) {
  if (value === "repo_wiki_v1") {
    return "知识库 v1";
  }
  if (value.toLowerCase().includes("ai")) {
    return "AI 生成";
  }
  return value;
}

function pageTypeLabel(value: string) {
  const labels: Record<string, string> = {
    architecture: "架构",
    overview: "总览",
    setup: "启动",
    api: "接口",
    quality: "质量",
    security: "安全",
    module: "模块",
    guide: "指南"
  };
  return labels[value] ?? value;
}
