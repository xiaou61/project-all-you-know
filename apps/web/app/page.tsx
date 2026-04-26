"use client";

import { useEffect, useState } from "react";
import { AiSettingsPanel } from "@/components/AiSettingsPanel";
import { AuthPanel } from "@/components/AuthPanel";
import { RepositoryForm } from "@/components/RepositoryForm";
import { RepositoryList } from "@/components/RepositoryList";
import { deleteRepository, listRepositories, type AuthResponse, type Repository } from "@/lib/api";

export default function HomePage() {
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(false);
  const [deletingId, setDeletingId] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const storedToken = localStorage.getItem("codeintel.token") ?? "";
    const storedEmail = localStorage.getItem("codeintel.email") ?? "";
    if (storedToken) {
      setToken(storedToken);
      setEmail(storedEmail);
      void load(storedToken);
    }
  }, []);

  async function load(nextToken = token) {
    setLoading(true);
    setError("");
    try {
      setRepositories(await listRepositories(nextToken));
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  }

  function onAuth(response: AuthResponse) {
    setToken(response.access_token);
    setEmail(response.user.email);
    void load(response.access_token);
  }

  function logout() {
    localStorage.removeItem("codeintel.token");
    localStorage.removeItem("codeintel.email");
    setToken("");
    setEmail("");
    setRepositories([]);
  }

  async function removeRepository(repository: Repository) {
    if (!token) {
      return;
    }
    const confirmed = window.confirm(`确定删除 ${repository.owner}/${repository.name} 吗？`);
    if (!confirmed) {
      return;
    }
    setDeletingId(repository.id);
    setError("");
    try {
      await deleteRepository(token, repository.id);
      setRepositories((current) => current.filter((item) => item.id !== repository.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败");
    } finally {
      setDeletingId("");
    }
  }

  if (!token) {
    return <AuthPanel onAuth={onAuth} />;
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <strong>Code Intelligence</strong>
          <span>GitHub 项目理解平台</span>
        </div>
        <div className="topbar-actions">
          <span>{email}</span>
          <button className="ghost-button" onClick={logout} type="button">
            退出
          </button>
        </div>
      </header>
      <div className="content-grid">
        <aside className="sidebar">
          <AiSettingsPanel token={token} />
          <RepositoryForm
            token={token}
            onCreated={(repository) => {
              setRepositories((current) => [repository, ...current.filter((item) => item.id !== repository.id)]);
            }}
          />
        </aside>
        <section className="main-column">
          {error ? <p className="form-error">{error}</p> : null}
          {loading ? (
            <section className="panel">正在加载仓库...</section>
          ) : (
            <RepositoryList
              deletingId={deletingId}
              onDelete={(repository) => void removeRepository(repository)}
              repositories={repositories}
            />
          )}
        </section>
      </div>
    </main>
  );
}
