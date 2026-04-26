"use client";

import { CheckCircle2, KeyRound, PlugZap, Save } from "lucide-react";
import { useEffect, useState } from "react";
import {
  CHAT_MODEL_OPTIONS,
  EMBEDDING_MODEL_OPTIONS,
  getAiSettings,
  saveAiSettings,
  testAiSettings,
  type AiSettings
} from "@/lib/api";

export function AiSettingsPanel({ token }: { token: string }) {
  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("gpt-5.5");
  const [embeddingModel, setEmbeddingModel] = useState("text-embedding-3-small");
  const [loading, setLoading] = useState(false);
  const [testing, setTesting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const result = await getAiSettings(token);
        setSettings(result);
        setBaseUrl(result.base_url ?? "");
        setModel(isKnownChatModel(result.model) ? result.model : "gpt-5.5");
        setEmbeddingModel(result.embedding_model);
      } catch (err) {
        setError(err instanceof Error ? err.message : "AI 配置加载失败");
      }
    }
    void load();
  }, [token]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const result = await saveAiSettings(token, {
        base_url: clean(baseUrl),
        api_key: apiKey.trim() || null,
        model,
        embedding_model: embeddingModel
      });
      setSettings(result);
      setApiKey("");
      setMessage("已保存");
    } catch (err) {
      setError(err instanceof Error ? err.message : "保存失败");
    } finally {
      setLoading(false);
    }
  }

  async function testConnection() {
    setTesting(true);
    setError("");
    setMessage("");
    try {
      const result = await testAiSettings(token, {
        base_url: clean(baseUrl),
        api_key: apiKey.trim() || null,
        model
      });
      if (result.ok) {
        setMessage(`${result.message}${result.latency_ms ? ` · ${result.latency_ms}ms` : ""}`);
      } else {
        setError(result.message);
      }
      const latest = await getAiSettings(token);
      setSettings(latest);
    } catch (err) {
      setError(err instanceof Error ? err.message : "测试失败");
    } finally {
      setTesting(false);
    }
  }

  return (
    <section className="panel ai-settings-panel ai-settings-card">
      <div className="ai-settings-heading">
        <div className="ai-settings-title">
          <span className="settings-icon">
            <KeyRound size={16} />
          </span>
          <div>
            <h2>AI 配置</h2>
            <p>OpenAI 兼容接口，用于生成 Wiki 和仓库对话。</p>
          </div>
        </div>
        <span className={settings?.api_key_configured ? "settings-badge ready" : "settings-badge"}>
          {settings?.api_key_configured ? settings.api_key_hint ?? "已配置" : "未配置"}
        </span>
      </div>
      <form className="ai-settings-form" onSubmit={submit}>
        <label>
          <span>Base URL</span>
          <input
            value={baseUrl}
            onChange={(event) => setBaseUrl(event.target.value)}
            placeholder="https://api.openai.com/v1"
          />
        </label>
        <label>
          <span>API Key</span>
          <input
            autoComplete="off"
            value={apiKey}
            onChange={(event) => setApiKey(event.target.value)}
            placeholder={settings?.api_key_configured ? "留空则沿用已保存密钥" : "sk-..."}
            type="password"
          />
        </label>
        <div className="settings-two-col">
          <label>
            <span>对话模型</span>
            <select value={model} onChange={(event) => setModel(event.target.value)}>
              {CHAT_MODEL_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <small>{CHAT_MODEL_OPTIONS.find((option) => option.value === model)?.description}</small>
          </label>
          <label>
            <span>Embedding</span>
            <select value={embeddingModel} onChange={(event) => setEmbeddingModel(event.target.value)}>
              {EMBEDDING_MODEL_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="button-row">
          <button className="icon-button primary" disabled={loading} type="submit">
            <Save size={16} />
            <span>{loading ? "保存中" : "保存"}</span>
          </button>
          <button className="ghost-button" disabled={testing} onClick={() => void testConnection()} type="button">
            <PlugZap size={16} />
            <span>{testing ? "测试中" : "测试连接"}</span>
          </button>
        </div>
      </form>
      {settings?.is_valid ? (
        <p className="success-note">
          <CheckCircle2 size={15} />
          <span>连接已验证{settings.last_tested_at ? ` · ${new Date(settings.last_tested_at).toLocaleString()}` : ""}</span>
        </p>
      ) : null}
      {message ? <p className="success-note">{message}</p> : null}
      {error || settings?.last_error ? <p className="form-error">{error || settings?.last_error}</p> : null}
    </section>
  );
}

function clean(value: string) {
  const trimmed = value.trim();
  return trimmed || null;
}

function isKnownChatModel(value: string) {
  return CHAT_MODEL_OPTIONS.some((option) => option.value === value);
}
