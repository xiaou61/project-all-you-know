"use client";

import { Send } from "lucide-react";
import { useEffect, useState } from "react";
import { chatWithRepository } from "@/lib/api";
import type { SuggestedQuestion } from "@/components/UnderstandingPanel";

type Message = {
  role: "user" | "assistant";
  content: string;
  citations?: Record<string, unknown>[];
};

export function ChatPanel({
  token,
  repositoryId,
  suggestedQuestions = [],
  questionDraft
}: {
  token: string;
  repositoryId: string;
  suggestedQuestions?: SuggestedQuestion[];
  questionDraft?: { id: number; prompt: string } | null;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (questionDraft?.prompt) {
      setInput(questionDraft.prompt);
    }
  }, [questionDraft]);

  async function sendMessage(value: string) {
    const trimmed = value.trim();
    if (!trimmed || loading) {
      return;
    }
    setInput("");
    setError("");
    setLoading(true);
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    try {
      const response = await chatWithRepository(token, repositoryId, trimmed, sessionId);
      setSessionId(response.session_id);
      setMessages((current) => [
        ...current,
        { role: "assistant", content: response.message, citations: response.citations }
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "对话失败");
    } finally {
      setLoading(false);
    }
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    await sendMessage(input);
  }

  return (
    <section className="panel chat-panel">
      <div className="panel-header">
        <h2>仓库问答</h2>
        <span>{loading ? "回答中" : "基于当前分析结果"}</span>
      </div>
      <div className="messages">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <p className="muted">基于 Wiki、源码证据和分析产物回答。</p>
            {suggestedQuestions.length ? (
              <div className="question-chip-list compact">
                {suggestedQuestions.slice(0, 5).map((question) => (
                  <button
                    className="question-chip"
                    disabled={loading}
                    key={question.prompt}
                    onClick={() => void sendMessage(question.prompt)}
                    type="button"
                  >
                    <span>{question.category ?? "追问"}</span>
                    {question.prompt}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        ) : (
          messages.map((message, index) => (
            <div className={`message message-${message.role}`} key={`${message.role}-${index}`}>
              <span>{message.role === "user" ? "你" : "AI"}</span>
              <p>{message.content}</p>
              {message.citations?.length ? (
                <div className="citation-list">
                  {message.citations.slice(0, 8).map((citation, citationIndex) => (
                    <code key={`${JSON.stringify(citation)}-${citationIndex}`}>
                      {String(citation.file_path ?? citation.artifact_type ?? citation.wiki_page ?? "context")}
                    </code>
                  ))}
                </div>
              ) : null}
            </div>
          ))
        )}
      </div>
      {error ? <p className="form-error">{error}</p> : null}
      <form className="chat-form" onSubmit={submit}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="向这个仓库提问"
        />
        <button className="icon-button primary" disabled={loading} type="submit" title="发送">
          <Send size={16} />
          <span>发送</span>
        </button>
      </form>
    </section>
  );
}
