import Link from "next/link";
import { Trash2 } from "lucide-react";
import type { Repository } from "@/lib/api";
import { StatusPill } from "./StatusPill";

export function RepositoryList({
  deletingId,
  onDelete,
  repositories
}: {
  deletingId?: string;
  onDelete?: (repository: Repository) => void;
  repositories: Repository[];
}) {
  if (!repositories.length) {
    return (
      <section className="panel empty-state">
        <h2>还没有仓库</h2>
        <p>添加一个公开 GitHub 仓库后，后台会开始分析项目结构。</p>
      </section>
    );
  }

  return (
    <section className="panel repo-list">
      <div className="panel-header">
        <h2>仓库</h2>
        <span>{repositories.length} 个项目</span>
      </div>
      {repositories.map((repository) => (
        <div className="repo-row" key={repository.id}>
          <Link className="repo-row-main" href={`/repositories/${repository.id}`}>
            <div>
              <strong>
                {repository.owner}/{repository.name}
              </strong>
              <p>{repository.url}</p>
            </div>
            <div className="repo-row-meta">
              <StatusPill status={repository.analysis_status} />
              <span>{formatDate(repository.last_analyzed_at ?? repository.updated_at)}</span>
            </div>
          </Link>
          {onDelete ? (
            <button
              aria-label={`删除 ${repository.owner}/${repository.name}`}
              className="icon-only danger"
              disabled={deletingId === repository.id}
              onClick={() => onDelete(repository)}
              title="删除仓库"
              type="button"
            >
              <Trash2 size={16} />
            </button>
          ) : null}
        </div>
      ))}
    </section>
  );
}

function formatDate(value: string | null) {
  if (!value) {
    return "暂无分析";
  }
  return new Date(value).toLocaleString();
}
