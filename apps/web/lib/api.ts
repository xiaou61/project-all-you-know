export type User = {
  id: string;
  email: string;
  created_at: string;
};

export type Repository = {
  id: string;
  provider: string;
  owner: string;
  name: string;
  url: string;
  default_branch: string | null;
  last_commit_sha: string | null;
  last_fetched_at: string | null;
  last_analyzed_at: string | null;
  last_wiki_published_at: string | null;
  analysis_status: string;
  created_at: string;
  updated_at: string;
};

export type AnalysisJob = {
  id: string;
  repository_id: string;
  status: string;
  stage: string;
  commit_sha: string | null;
  force_rebuild: boolean;
  error_message: string | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  updated_at: string;
};

export type Artifact = {
  id: string;
  artifact_type: string;
  schema_version: string;
  title: string | null;
  renderer: string | null;
  content: Record<string, unknown>;
  created_at: string;
};

export type WikiPage = {
  id: string;
  page_type: string;
  slug: string;
  title: string;
  summary: string | null;
  body: string;
  order_index: number;
  source_artifacts: Record<string, unknown>[];
  created_at: string;
  updated_at: string;
};

export type WikiVersion = {
  id: string;
  repository_id: string;
  analysis_job_id: string;
  commit_sha: string | null;
  schema_version: string;
  generator: string;
  page_count: number;
  nav: Record<string, unknown>[];
  source_artifacts: Record<string, unknown>[];
  created_at: string;
  updated_at: string;
  pages: WikiPage[];
};

export type RepositoryDetail = Repository & {
  latest_job: AnalysisJob | null;
  artifacts: Artifact[];
  wiki_version: WikiVersion | null;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

export type AiSettings = {
  provider: string;
  base_url: string | null;
  model: string;
  embedding_model: string;
  api_key_configured: boolean;
  api_key_hint: string | null;
  is_valid: boolean;
  last_tested_at: string | null;
  last_error: string | null;
};

export type AiSettingsInput = {
  base_url?: string | null;
  api_key?: string | null;
  model: string;
  embedding_model: string;
};

export type AiSettingsTestResponse = {
  ok: boolean;
  message: string;
  model: string;
  base_url: string | null;
  latency_ms: number | null;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export const CHAT_MODEL_OPTIONS = [
  { value: "gpt-5.5", label: "GPT-5.5", description: "推荐，复杂代码理解与文档生成" },
  { value: "gpt-5.5-pro", label: "GPT-5.5 Pro", description: "更强但更慢，适合困难分析" },
  { value: "gpt-5.4", label: "GPT-5.4", description: "成本更低的通用选择" },
  { value: "gpt-5.4-mini", label: "GPT-5.4 mini", description: "更快更省，适合日常问答" },
  { value: "gpt-5.4-nano", label: "GPT-5.4 nano", description: "低延迟轻量任务" }
] as const;

export const EMBEDDING_MODEL_OPTIONS = [
  { value: "text-embedding-3-small", label: "text-embedding-3-small" },
  { value: "text-embedding-3-large", label: "text-embedding-3-large" }
] as const;

export async function register(email: string, password: string): Promise<AuthResponse> {
  return request("/api/auth/register", {
    method: "POST",
    body: { email, password }
  });
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  return request("/api/auth/login", {
    method: "POST",
    body: { email, password }
  });
}

export async function listRepositories(token: string): Promise<Repository[]> {
  return request("/api/repositories", { token });
}

export async function getAiSettings(token: string): Promise<AiSettings> {
  return request("/api/ai-settings", { token });
}

export async function saveAiSettings(token: string, body: AiSettingsInput): Promise<AiSettings> {
  return request("/api/ai-settings", {
    method: "PUT",
    token,
    body
  });
}

export async function testAiSettings(
  token: string,
  body: Pick<AiSettingsInput, "base_url" | "api_key" | "model">
): Promise<AiSettingsTestResponse> {
  return request("/api/ai-settings/test", {
    method: "POST",
    token,
    body
  });
}

export async function addRepository(token: string, url: string): Promise<RepositoryDetail> {
  return request("/api/repositories", {
    method: "POST",
    token,
    body: { url }
  });
}

export async function getRepository(token: string, id: string): Promise<RepositoryDetail> {
  return request(`/api/repositories/${id}`, { token });
}

export async function deleteRepository(token: string, id: string): Promise<void> {
  return request(`/api/repositories/${id}`, {
    method: "DELETE",
    token
  });
}

export async function refreshRepository(
  token: string,
  id: string,
  force_rebuild = false
): Promise<AnalysisJob> {
  return request(`/api/repositories/${id}/refresh`, {
    method: "POST",
    token,
    body: { force_rebuild }
  });
}

export async function chatWithRepository(
  token: string,
  id: string,
  message: string,
  session_id?: string
): Promise<{ session_id: string; message: string; citations: Record<string, unknown>[] }> {
  return request(`/api/repositories/${id}/chat`, {
    method: "POST",
    token,
    body: { message, session_id }
  });
}

async function request<T>(
  path: string,
  options: {
    method?: string;
    token?: string;
    body?: unknown;
  } = {}
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? "GET",
    headers: {
      "Content-Type": "application/json",
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {})
    },
    body: options.body ? JSON.stringify(options.body) : undefined
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "请求失败" }));
    throw new Error(formatApiError(payload.detail));
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

function formatApiError(detail: unknown): string {
  if (!detail) {
    return "请求失败";
  }
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    const messages = detail.map(formatApiError).filter(Boolean);
    return messages.join("；") || "请求失败";
  }
  if (typeof detail === "object") {
    const record = detail as Record<string, unknown>;
    const message = record.msg ?? record.message ?? record.detail;
    const location = Array.isArray(record.loc) ? record.loc.filter((item) => item !== "body").join(".") : "";
    const formatted = message ? String(message) : JSON.stringify(record);
    return location ? `${location}: ${formatted}` : formatted;
  }
  return String(detail);
}
