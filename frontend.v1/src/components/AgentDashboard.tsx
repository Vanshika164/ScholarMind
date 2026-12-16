import {
  Activity,
  CheckCircle2,
  Compass,
  FileText,
  Globe,
  Lightbulb,
  ListChecks,
  ShieldAlert,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ResearchQueryDetail } from "../types/research";
import { ThreeKnowledgeGraph } from "./ThreeKnowledgeGraph";

export function AgentDashboard({ detail }: { detail: ResearchQueryDetail }) {
  const uniqueSources = detail.sources.filter((s) => !s.is_duplicate);

  const providerCounts = uniqueSources.reduce<Record<string, number>>((acc, s) => {
    acc[s.provider] = (acc[s.provider] || 0) + 1;
    return acc;
  }, {});
  const providerData = Object.entries(providerCounts).map(([provider, count]) => ({
    provider: provider.replace("_", " "),
    count,
  }));

  const verificationCounts = [
    {
      name: "Verified",
      value: detail.findings.filter((f) => f.verification_status === "verified").length,
      color: "#059669",
    },
    {
      name: "Conflicting",
      value: detail.findings.filter((f) => f.verification_status === "conflicting").length,
      color: "#d97706",
    },
    {
      name: "Unsupported",
      value: detail.findings.filter((f) => f.verification_status === "unsupported").length,
      color: "#dc2626",
    },
  ].filter((d) => d.value > 0);

  const totalChunks = detail.documents.reduce((sum, d) => sum + d.chunk_count, 0);
  const analysis = detail.analysis_json;
  const plan = detail.plan_json;

  return (
    <div className="space-y-6">
      {/* Summary Metrics */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="paper-card-hover rounded-2xl border-t-2 border-t-teal-700 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-stone-500">
            <span>Subtasks</span>
            <span className="rounded-lg bg-teal-50 p-1.5 text-teal-700">
              <ListChecks className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-stone-900">
            {detail.tasks.length}
          </div>
          <div className="mt-0.5 text-[11px] text-stone-500">Planned search angles</div>
        </div>

        <div className="paper-card-hover rounded-2xl border-t-2 border-t-blue-700 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-stone-500">
            <span>Unique Sources</span>
            <span className="rounded-lg bg-blue-50 p-1.5 text-blue-700">
              <Globe className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-stone-900">
            {uniqueSources.length}
          </div>
          <div className="mt-0.5 text-[11px] text-stone-500">
            {detail.sources.length - uniqueSources.length} duplicates removed
          </div>
        </div>

        <div className="paper-card-hover rounded-2xl border-t-2 border-t-amber-600 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-stone-500">
            <span>Indexed Passages</span>
            <span className="rounded-lg bg-amber-50 p-1.5 text-amber-700">
              <FileText className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-stone-900">{totalChunks}</div>
          <div className="mt-0.5 text-[11px] text-stone-500">
            Across {detail.documents.length} documents
          </div>
        </div>

        <div className="paper-card-hover rounded-2xl border-t-2 border-t-emerald-600 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-stone-500">
            <span>Verified Claims</span>
            <span className="rounded-lg bg-emerald-50 p-1.5 text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
            </span>
          </div>
          <div className="mt-2 font-serif text-3xl font-semibold text-stone-900">
            {detail.findings.filter((f) => f.verification_status === "verified").length} /{" "}
            {detail.findings.length}
          </div>
          <div className="mt-0.5 text-[11px] text-stone-500">Checked against sources</div>
        </div>
      </div>

      {/* Research Plan & Synthesis */}
      {(plan || analysis) && (
        <div className="grid gap-5 lg:grid-cols-2">
          {plan && (
            <div className="paper-card rounded-2xl p-5">
              <div className="mb-3 flex items-center gap-2">
                <div className="rounded-lg bg-teal-50 p-1.5 text-teal-700">
                  <Compass className="h-4 w-4" />
                </div>
                <h3 className="text-sm font-semibold text-stone-900">Research Plan & Objectives</h3>
              </div>
              {plan.refined_topic && (
                <p className="rounded-xl bg-[#FAF9F5] px-3 py-2 text-xs font-medium text-teal-900">
                  {plan.refined_topic}
                </p>
              )}
              {plan.research_objectives && plan.research_objectives.length > 0 && (
                <ul className="mt-3 space-y-2 text-xs text-stone-600">
                  {plan.research_objectives.map((obj, idx) => (
                    <li key={idx} className="flex items-start gap-2.5">
                      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-700" />
                      <span className="leading-relaxed">{obj}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {analysis && (
            <div className="paper-card rounded-2xl p-5">
              <div className="mb-3 flex items-center gap-2">
                <div className="rounded-lg bg-amber-50 p-1.5 text-amber-700">
                  <Lightbulb className="h-4 w-4" />
                </div>
                <h3 className="text-sm font-semibold text-stone-900">Key Takeaways & Gaps</h3>
              </div>
              {analysis.executive_summary && (
                <p className="text-xs leading-relaxed text-stone-600">{analysis.executive_summary}</p>
              )}
              {analysis.research_gaps && analysis.research_gaps.length > 0 && (
                <div className="mt-3.5 flex flex-wrap gap-1.5">
                  {analysis.research_gaps.slice(0, 4).map((gap, idx) => (
                    <span
                      key={idx}
                      className="rounded-lg border border-amber-200 bg-amber-50/80 px-2.5 py-1 text-[11px] text-amber-900"
                    >
                      Gap: {gap}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* 3D Topic & Evidence Map */}
      <ThreeKnowledgeGraph detail={detail} />

      {/* Charts */}
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="paper-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-stone-900">Sources by Provider</h3>
          <p className="mb-3 text-xs text-stone-500">Tavily Web, arXiv, and Semantic Scholar</p>
          <div className="h-56">
            {providerData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={providerData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                  <XAxis dataKey="provider" stroke="#78716c" fontSize={12} />
                  <YAxis stroke="#78716c" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#ffffff",
                      borderColor: "#e7e5e4",
                      borderRadius: "10px",
                      fontSize: "12px",
                      color: "#1c1917",
                    }}
                  />
                  <Bar dataKey="count" fill="#0f766e" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-stone-400">
                Waiting for sources...
              </div>
            )}
          </div>
        </div>

        <div className="paper-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-stone-900">Claim Verification</h3>
          <p className="mb-3 text-xs text-stone-500">Evidence support across collected papers</p>
          <div className="h-56">
            {verificationCounts.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={verificationCounts}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={54}
                    outerRadius={84}
                    paddingAngle={4}
                  >
                    {verificationCounts.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#ffffff",
                      borderColor: "#e7e5e4",
                      borderRadius: "10px",
                      fontSize: "12px",
                      color: "#1c1917",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-stone-400">
                Fact-checking pending...
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Findings & Activity Log */}
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="paper-card rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-emerald-700" />
            <h3 className="text-sm font-semibold text-stone-900">Fact-Checked Findings</h3>
          </div>
          <div className="max-h-80 space-y-2.5 overflow-y-auto pr-1">
            {detail.findings.length === 0 ? (
              <p className="text-xs text-stone-400">No findings synthesized yet.</p>
            ) : (
              detail.findings.map((f) => {
                const badgeClass =
                  f.verification_status === "verified"
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                    : f.verification_status === "conflicting"
                    ? "border-amber-200 bg-amber-50 text-amber-800"
                    : "border-red-200 bg-red-50 text-red-800";
                const confPct = Math.round(f.confidence_score * 100);
                return (
                  <div key={f.id} className="rounded-xl border border-stone-200 bg-[#FAF9F5] p-3.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${badgeClass}`}>
                        {f.verification_status}
                      </span>
                      <span className="font-mono text-[11px] text-stone-500">
                        {confPct}% conf. • {f.citation_source_ids.length} citations
                      </span>
                    </div>
                    <p className="mt-2 text-xs font-semibold text-stone-900">{f.claim}</p>
                    <p className="mt-1 text-xs leading-relaxed text-stone-600">{f.summary}</p>
                    <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-stone-200">
                      <div
                        className="h-full rounded-full bg-teal-700"
                        style={{ width: `${Math.min(100, confPct)}%` }}
                      />
                    </div>
                    {f.conflict_notes && (
                      <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-900">
                        Note: {f.conflict_notes}
                      </p>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>

        <div className="paper-card rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <Activity className="h-4 w-4 text-teal-700" />
            <h3 className="text-sm font-semibold text-stone-900">Activity Log</h3>
          </div>
          <div className="max-h-80 space-y-2 overflow-y-auto pr-1 text-xs">
            {detail.execution_logs.length === 0 ? (
              <p className="text-stone-400">Waiting for activity...</p>
            ) : (
              detail.execution_logs.map((log) => (
                <div
                  key={log.id}
                  className="flex items-start justify-between gap-2 rounded-xl border border-stone-200 bg-[#FAF9F5] px-3 py-2.5"
                >
                  <div>
                    <span className="font-semibold text-stone-800">{log.agent_name}</span>{" "}
                    <span className="font-mono text-[11px] text-stone-400">({log.stage})</span>
                    <p className="mt-0.5 text-[11px] text-stone-600">{log.message}</p>
                  </div>
                  {log.duration_ms !== null && log.duration_ms !== undefined && (
                    <span className="shrink-0 rounded bg-white px-2 py-0.5 font-mono text-[10px] text-stone-500 ring-1 ring-stone-200">
                      {log.duration_ms}ms
                    </span>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
