import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  BookOpen,
  FileText,
  Gauge,
  Layers,
  Loader2,
  MessageSquare,
  Send,
  Zap,
} from "lucide-react";
import { api } from "../api/client";
import { AgentDashboard } from "../components/AgentDashboard";
import { HistorySidebar } from "../components/HistorySidebar";
import { ProgressTracker } from "../components/ProgressTracker";
import { ReportChat } from "../components/ReportChat";
import { ReportViewer } from "../components/ReportViewer";
import { SourcesPanel } from "../components/SourcesPanel";
import type {
  GeneratedReport,
  ResearchProject,
  ResearchQueryDetail,
} from "../types/research";

type WorkspaceTab = "dashboard" | "sources" | "report" | "chat";

const SAMPLE_PROMPTS = [
  "Multi-agent RAG architectures for automated scientific literature synthesis",
  "Comparative evaluation of Sparse vs Dense Retrieval in biomedical QA",
  "Safety, hallucination mitigation, and fact-checking in autonomous LLM agents",
];

const DEPTH_OPTIONS: {
  id: "quick" | "standard" | "deep";
  title: string;
  subtitle: string;
  icon: typeof Zap;
}[] = [
  { id: "quick", title: "Quick", subtitle: "3 subtasks • Fast overview", icon: Zap },
  { id: "standard", title: "Standard", subtitle: "4 subtasks • Balanced", icon: Gauge },
  { id: "deep", title: "Deep", subtitle: "5–6 subtasks • Thorough", icon: Layers },
];

export function WorkspacePage() {
  const [projects, setProjects] = useState<ResearchProject[]>([]);
  const [activeQueryId, setActiveQueryId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ResearchQueryDetail | null>(null);
  const [report, setReport] = useState<GeneratedReport | null>(null);
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("dashboard");

  const [queryText, setQueryText] = useState("");
  const [projectTitle, setProjectTitle] = useState("");
  const [depth, setDepth] = useState<"quick" | "standard" | "deep">("standard");
  const [maxSources, setMaxSources] = useState(12);
  const [launching, setLaunching] = useState(false);
  const [submittingApproval, setSubmittingApproval] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadProjects = useCallback(async () => {
    try {
      const list = await api.listProjects();
      setProjects(list);
    } catch (err) {
      console.error(err);
    }
  }, []);

  const loadRunDetail = useCallback(async (queryId: string) => {
    try {
      const d = await api.getRunDetail(queryId);
      setDetail(d);
      if (d.has_report) {
        const rep = await api.getReport(queryId);
        setReport(rep);
      } else {
        setReport(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load research details.");
    }
  }, []);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    if (!activeQueryId) {
      setDetail(null);
      setReport(null);
      return;
    }
    loadRunDetail(activeQueryId);
  }, [activeQueryId, loadRunDetail]);

  useEffect(() => {
    if (!activeQueryId || !detail) return;
    if (detail.status === "completed" || detail.status === "failed" || detail.status === "awaiting_approval") {
      return;
    }

    const source = new EventSource(api.getStreamUrl(activeQueryId));
    source.onmessage = () => {
      loadRunDetail(activeQueryId);
      loadProjects();
    };
    source.onerror = () => {
      source.close();
    };

    const poll = setInterval(() => {
      loadRunDetail(activeQueryId);
      loadProjects();
    }, 3000);

    return () => {
      source.close();
      clearInterval(poll);
    };
  }, [activeQueryId, detail?.status, loadRunDetail, loadProjects]);

  const handleLaunch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (queryText.trim().length < 5) return;

    setError(null);
    setLaunching(true);
    try {
      const created = await api.startRun({
        query_text: queryText.trim(),
        project_title: projectTitle.trim() || undefined,
        depth,
        max_sources: maxSources,
      });
      await loadProjects();
      setActiveQueryId(created.id);
      setActiveTab("dashboard");
      setQueryText("");
      setProjectTitle("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start research run.");
    } finally {
      setLaunching(false);
    }
  };

  const handleApproval = async (decision: "approve" | "revise", feedback?: string) => {
    if (!activeQueryId) return;
    setError(null);
    setSubmittingApproval(true);
    try {
      await api.approveRun(activeQueryId, decision, feedback);
      await loadRunDetail(activeQueryId);
      await loadProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval submission failed.");
    } finally {
      setSubmittingApproval(false);
    }
  };

  const handleDeleteQuery = async (queryId: string) => {
    try {
      await api.deleteRun(queryId);
      if (activeQueryId === queryId) {
        setActiveQueryId(null);
      }
      await loadProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete research run.");
    }
  };

  return (
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[280px_1fr]">
      <div className="lg:sticky lg:top-20 lg:h-[calc(100vh-6.5rem)]">
        <HistorySidebar
          projects={projects}
          activeQueryId={activeQueryId}
          onSelectQuery={(id) => {
            setActiveQueryId(id);
            setActiveTab("dashboard");
          }}
          onNewResearch={() => setActiveQueryId(null)}
          onDeleteQuery={handleDeleteQuery}
        />
      </div>

      <main className="min-w-0 space-y-6">
        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800">
            {error}
          </div>
        )}

        {!activeQueryId ? (
          <section className="paper-card rounded-2xl p-6 sm:p-8">
            <div className="mb-6 border-b border-stone-100 pb-4">
              <h1 className="font-serif text-2xl font-semibold text-stone-900">
                Start a new research study
              </h1>
              <p className="mt-1 text-xs text-stone-500">
                Enter your question below. ScholarMind will plan subtasks, gather papers, verify claims,
                and pause for your review before writing the report.
              </p>
            </div>

            <form onSubmit={handleLaunch} className="space-y-5">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-stone-700">
                  Research question or topic
                </label>
                <textarea
                  required
                  minLength={5}
                  rows={3}
                  value={queryText}
                  onChange={(e) => setQueryText(e.target.value)}
                  placeholder="What would you like to investigate?"
                  className="w-full rounded-xl border border-stone-300 bg-[#FCFBF8] p-3.5 text-sm text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:bg-white focus:outline-none"
                />
                <div className="mt-2.5 flex flex-wrap items-center gap-2">
                  <span className="text-[11px] text-stone-400">Examples:</span>
                  {SAMPLE_PROMPTS.map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      onClick={() => setQueryText(sample)}
                      className="rounded-full border border-stone-200 bg-stone-50 px-3 py-1 text-[11px] text-stone-600 transition hover:border-teal-700/40 hover:bg-teal-50 hover:text-teal-900"
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-stone-700">
                  Research depth
                </label>
                <div className="grid gap-3 sm:grid-cols-3">
                  {DEPTH_OPTIONS.map((opt) => {
                    const Icon = opt.icon;
                    const active = depth === opt.id;
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setDepth(opt.id)}
                        className={`flex items-start gap-3 rounded-xl border p-3 text-left transition ${
                          active
                            ? "border-teal-700 bg-teal-50/70"
                            : "border-stone-200 bg-white hover:border-stone-300"
                        }`}
                      >
                        <div
                          className={`rounded-lg p-1.5 ${
                            active ? "bg-teal-700 text-white" : "bg-stone-100 text-stone-500"
                          }`}
                        >
                          <Icon className="h-4 w-4" />
                        </div>
                        <div>
                          <div className="text-xs font-semibold text-stone-900">{opt.title}</div>
                          <div className="mt-0.5 text-[11px] text-stone-500">{opt.subtitle}</div>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-stone-700">
                    Project title (optional)
                  </label>
                  <input
                    type="text"
                    value={projectTitle}
                    onChange={(e) => setProjectTitle(e.target.value)}
                    placeholder="Auto-named from your topic"
                    className="w-full rounded-xl border border-stone-300 bg-white px-3.5 py-2 text-xs text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
                  />
                </div>

                <div>
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="font-medium text-stone-700">Max unique sources</span>
                    <span className="font-mono font-semibold text-teal-800">{maxSources}</span>
                  </div>
                  <input
                    type="range"
                    min={4}
                    max={25}
                    value={maxSources}
                    onChange={(e) => setMaxSources(Number(e.target.value))}
                    className="mt-2 w-full accent-teal-700"
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-4 border-t border-stone-100 pt-4">
                <p className="text-[11px] text-stone-500">
                  Pauses for your review before generating the final report.
                </p>
                <button
                  type="submit"
                  disabled={launching || queryText.trim().length < 5}
                  className="flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-teal-800 disabled:opacity-50"
                >
                  {launching ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                  Start Research
                </button>
              </div>
            </form>
          </section>
        ) : detail ? (
          <>
            <ProgressTracker
              detail={detail}
              onApprove={handleApproval}
              submittingApproval={submittingApproval}
            />

            {/* Clean Tabs */}
            <div className="flex flex-wrap items-center gap-1.5 border-b border-stone-200 pb-3">
              <button
                onClick={() => setActiveTab("dashboard")}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition ${
                  activeTab === "dashboard"
                    ? "bg-teal-700 text-white"
                    : "bg-white text-stone-600 ring-1 ring-stone-200 hover:text-stone-900"
                }`}
              >
                <BarChart3 className="h-3.5 w-3.5" />
                Overview & 3D Map
              </button>
              <button
                onClick={() => setActiveTab("sources")}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition ${
                  activeTab === "sources"
                    ? "bg-teal-700 text-white"
                    : "bg-white text-stone-600 ring-1 ring-stone-200 hover:text-stone-900"
                }`}
              >
                <BookOpen className="h-3.5 w-3.5" />
                Sources ({detail.sources.length})
              </button>
              <button
                onClick={() => setActiveTab("report")}
                disabled={!report}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition disabled:opacity-45 ${
                  activeTab === "report"
                    ? "bg-teal-700 text-white"
                    : "bg-white text-stone-600 ring-1 ring-stone-200 hover:text-stone-900"
                }`}
              >
                <FileText className="h-3.5 w-3.5" />
                Report {report ? "" : "(Pending)"}
              </button>
              <button
                onClick={() => setActiveTab("chat")}
                disabled={detail.documents.length === 0}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition disabled:opacity-45 ${
                  activeTab === "chat"
                    ? "bg-teal-700 text-white"
                    : "bg-white text-stone-600 ring-1 ring-stone-200 hover:text-stone-900"
                }`}
              >
                <MessageSquare className="h-3.5 w-3.5" />
                Ask Report
              </button>
            </div>

            {activeTab === "dashboard" && <AgentDashboard detail={detail} />}
            {activeTab === "sources" && (
              <SourcesPanel sources={detail.sources} documents={detail.documents} />
            )}
            {activeTab === "report" && report && <ReportViewer report={report} />}
            {activeTab === "chat" && <ReportChat queryId={detail.id} />}
          </>
        ) : (
          <div className="paper-card flex h-64 items-center justify-center rounded-2xl text-xs text-stone-500">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-teal-700" />
            Loading workspace...
          </div>
        )}
      </main>
    </div>
  );
}
