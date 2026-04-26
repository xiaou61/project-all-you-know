"use client";

import { GitBranchPlus } from "lucide-react";
import { useState } from "react";
import { addRepository, type RepositoryDetail } from "@/lib/api";

export function RepositoryForm({
  token,
  onCreated
}: {
  token: string;
  onCreated: (repository: RepositoryDetail) => void;
}) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const repository = await addRepository(token, url);
      setUrl("");
      onCreated(repository);
    } catch (err) {
      setError(err instanceof Error ? err.message : "添加仓库失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>添加公开仓库</h2>
        <span>GitHub HTTPS URL</span>
      </div>
      <form className="repo-form" onSubmit={submit}>
        <input
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          placeholder="https://github.com/owner/repo"
        />
        <button className="icon-button primary" disabled={loading} type="submit">
          <GitBranchPlus size={16} />
          <span>{loading ? "创建中" : "添加"}</span>
        </button>
      </form>
      {error ? <p className="form-error">{error}</p> : null}
    </section>
  );
}

