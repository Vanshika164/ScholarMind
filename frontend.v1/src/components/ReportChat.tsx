import React, { useEffect, useRef, useState } from "react";
import { BookOpen, ExternalLink, Loader2, MessageSquare, Send, User } from "lucide-react";
import { api } from "../api/client";
import type { ChatMessage } from "../types/research";

const STARTER_QUESTIONS = [
  "Summarize the main verified findings with citations.",
  "Where do the collected papers disagree or note limitations?",
  "What future research directions are suggested?",
];

export function ReportChat({ queryId }: { queryId: string }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setLoadingHistory(true);
    setError(null);
    api
      .getChatHistory(queryId)
      .then(setMessages)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load chat history."))
      .finally(() => setLoadingHistory(false));
  }, [queryId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendPrompt = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    setError(null);
    setSending(true);
    setInput("");

    const optimisticUser: ChatMessage = {
      id: `temp-${Date.now()}`,
      query_id: queryId,
      role: "user",
      content: trimmed,
      citations_json: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const reply = await api.sendChatMessage(queryId, trimmed);
      setMessages((prev) => [...prev, reply]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to get answer.");
    } finally {
      setSending(false);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    await sendPrompt(input);
  };

  return (
    <div className="paper-card flex h-[600px] flex-col rounded-2xl p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 pb-3.5">
        <div className="flex items-center gap-2.5">
          <div className="rounded-lg bg-teal-50 p-2 text-teal-700">
            <MessageSquare className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-stone-900">Ask About This Report</h3>
            <p className="text-xs text-stone-500">
              Answers are grounded in your indexed sources and report sections
            </p>
          </div>
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto pr-2">
        {loadingHistory ? (
          <div className="flex h-full items-center justify-center text-xs text-stone-500">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-teal-700" />
            Loading conversation...
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <BookOpen className="mb-2.5 h-8 w-8 text-stone-300" />
            <p className="max-w-md text-xs text-stone-500">
              Ask a follow-up question about the collected literature, evidence, or conclusions.
            </p>
            <div className="mt-4 flex max-w-lg flex-wrap justify-center gap-2">
              {STARTER_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendPrompt(q)}
                  className="rounded-full border border-stone-200 bg-stone-50 px-3 py-1.5 text-[11px] text-stone-700 transition hover:border-teal-700/40 hover:bg-teal-50 hover:text-teal-900"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {msg.role === "assistant" && (
                <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
                  <BookOpen className="h-3.5 w-3.5" />
                </div>
              )}

              <div
                className={`max-w-[82%] rounded-2xl px-4 py-3 text-xs leading-relaxed ${
                  msg.role === "user"
                    ? "bg-teal-700 text-white"
                    : "border border-stone-200 bg-stone-50 text-stone-800"
                }`}
              >
                <div className="whitespace-pre-wrap">{msg.content}</div>

                {msg.citations_json && msg.citations_json.length > 0 && (
                  <div className="mt-3 space-y-1.5 border-t border-stone-200 pt-2">
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-stone-500">
                      Citations
                    </p>
                    {msg.citations_json.map((cit) => (
                      <a
                        key={`${msg.id}-c-${cit.number}`}
                        href={cit.url}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center justify-between gap-2 rounded-lg border border-stone-200 bg-white px-2.5 py-1.5 text-[11px] text-teal-800 hover:border-teal-600/40"
                      >
                        <span className="truncate">
                          <span className="font-mono font-semibold">[{cit.number}]</span> {cit.title}
                        </span>
                        <span className="flex shrink-0 items-center gap-1 font-mono text-[10px] text-stone-400">
                          {Math.round(cit.score * 100)}%
                          <ExternalLink className="h-3 w-3" />
                        </span>
                      </a>
                    ))}
                  </div>
                )}
              </div>

              {msg.role === "user" && (
                <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-stone-200 text-stone-700">
                  <User className="h-3.5 w-3.5" />
                </div>
              )}
            </div>
          ))
        )}
        <div ref={endRef} />
      </div>

      {error && (
        <div className="mt-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
          {error}
        </div>
      )}

      <form onSubmit={handleSend} className="mt-3 flex gap-2 border-t border-stone-200 pt-3">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question grounded in your research..."
          className="flex-1 rounded-xl border border-stone-300 bg-white px-4 py-2.5 text-xs text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="flex items-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2.5 text-xs font-medium text-white transition hover:bg-teal-800 disabled:opacity-50"
        >
          {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          Ask
        </button>
      </form>
    </div>
  );
}
