import React, { useState } from "react";
import { BookOpen, CheckCircle2, Loader2, Lock, Mail, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function AuthPage({ onSuccess }: { onSuccess: () => void }) {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, fullName, password);
      }
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-4xl items-center px-4 py-12">
      <div className="paper-card grid w-full overflow-hidden rounded-2xl lg:grid-cols-[0.95fr_1.05fr]">
        <div className="hidden flex-col justify-between border-r border-stone-200 bg-[#FAF9F5] p-8 lg:flex">
          <div>
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700 text-white">
              <BookOpen className="h-5 w-5" />
            </div>
            <h2 className="mt-5 font-serif text-2xl font-semibold text-stone-900">
              Your personal research notebook, backed by sources.
            </h2>
            <p className="mt-2.5 text-xs leading-relaxed text-stone-600">
              Sign in to keep your projects, collected literature, fact-check notes, PDF exports, and
              follow-up Q&A organized in one place.
            </p>
          </div>

          <div className="space-y-2.5 text-xs text-stone-700">
            {[
              "Search web articles, arXiv & Semantic Scholar",
              "Review findings before generating reports",
              "Export formatted PDF & Markdown papers",
              "Chat with your report using grounded citations",
            ].map((item) => (
              <div key={item} className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-700" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="p-8 sm:p-10">
          <div className="mb-6">
            <h1 className="font-serif text-2xl font-semibold text-stone-900">
              {mode === "login" ? "Welcome back" : "Create an account"}
            </h1>
            <p className="mt-1 text-xs text-stone-500">
              {mode === "login"
                ? "Sign in to open your ScholarMind workspace"
                : "Register to start saving research projects and reports"}
            </p>
          </div>

          <div className="mb-6 grid grid-cols-2 rounded-lg border border-stone-200 bg-stone-100 p-0.5 text-xs font-medium">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-md py-2 transition ${
                mode === "login" ? "bg-white text-stone-900 shadow-sm" : "text-stone-600"
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`rounded-md py-2 transition ${
                mode === "register" ? "bg-white text-stone-900 shadow-sm" : "text-stone-600"
              }`}
            >
              Register
            </button>
          </div>

          {error && (
            <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-stone-700">Full name</label>
                <div className="relative">
                  <User className="absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Ada Lovelace"
                    className="w-full rounded-xl border border-stone-300 bg-white py-2 pl-9 pr-4 text-sm text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-medium text-stone-700">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-xl border border-stone-300 bg-white py-2 pl-9 pr-4 text-sm text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-stone-700">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 8 characters"
                  className="w-full rounded-xl border border-stone-300 bg-white py-2 pl-9 pr-4 text-sm text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 py-2.5 text-sm font-medium text-white transition hover:bg-teal-800 disabled:opacity-50"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" />}
              {mode === "login" ? "Sign in" : "Create account"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
