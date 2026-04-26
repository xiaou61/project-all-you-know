"use client";

import { LogIn } from "lucide-react";
import { useState } from "react";
import { login, register, type AuthResponse } from "@/lib/api";

export function AuthPanel({ onAuth }: { onAuth: (response: AuthResponse) => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const response = mode === "login" ? await login(email, password) : await register(email, password);
      localStorage.setItem("codeintel.token", response.access_token);
      localStorage.setItem("codeintel.email", response.user.email);
      onAuth(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "认证失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-box">
        <div className="brand-mark">CI</div>
        <h1>Code Intelligence</h1>
        <p>输入公开 GitHub 仓库，生成项目说明文档、Wiki 页面并进行 AI 对话。</p>
        <div className="segmented">
          <button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")} type="button">
            登录
          </button>
          <button
            className={mode === "register" ? "active" : ""}
            onClick={() => setMode("register")}
            type="button"
          >
            注册
          </button>
        </div>
        <form className="auth-form" onSubmit={submit}>
          <label>
            邮箱
            <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" />
          </label>
          <label>
            密码
            <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" />
          </label>
          {error ? <p className="form-error">{error}</p> : null}
          <button className="primary wide" disabled={loading} type="submit">
            <LogIn size={16} />
            {loading ? "处理中" : mode === "login" ? "登录" : "创建账号"}
          </button>
        </form>
      </section>
    </main>
  );
}
