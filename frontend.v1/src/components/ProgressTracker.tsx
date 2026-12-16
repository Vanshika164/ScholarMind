import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  RotateCcw,
  ShieldCheck,
  ThumbsUp,
} from "lucide-react";
import type { ResearchQueryDetail } from "../types/research";

const WORKFLOW_STAGES = [
  { key: "planning", label: "Planning" },
  { key: "searching", label: "Literature Search" },
  { key: "collecting", label: "Extraction & RAG" },
  { key: "analyzing", label: "Synthesis" },
  { key: "fact_checking", label: "Fact-Checking" },
  { key: "awaiting_approval", label: "Your Review" },
  { key: "generating_report", label: "Final Report" },
];

function resolveStageIndex(stage: string, status: string): number {
  if (status === "completed" || stage === "completed") return WORKFLOW_STAGES.length;
  const map: Record<string, number> = {
    queued: 0,
    planning: 0,
    planning_done: 1,
    searching: 1,
    searching_done: 2,
    collecting: 2,
    collecting_done: 3,
    analyzing: 3,
    analyzing_done: 4,
    fact_checking: 4,
    awaiting_approval: 5,
    revising: 3,
    generating_report: 6,
  };
  return map[stage] ?? 0;
}

interface ProgressTrackerProps {
  detail: ResearchQueryDetail;
  onApprove: (decision: "approve" | "revise", feedback?: string) => Promise<void>;
  submittingApproval: boolean;
}

export function ProgressTracker({ detail, onApprove, submittingApproval }: ProgressTrackerProps) {
  const [feedback, setFeedback] = useState("");
  const currentIndex = resolveStageIndex(detail.current_stage, detail.status);

  const verifiedCount = detail.findings.filter((f) => f.verification_status === "verified").length;
  const conflictingCount = detail.findings.filter((f) => f.verification_status === "conflicting").length;
  const unsupportedCount = detail.findings.filter((f) => f.verification_status === "unsupported").length;

  return (
    <div className="paper-card space-y-5 rounded-2xl p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2 text-xs text-stone-500">
            <span className="font-medium text-teal-700">Research Run</span>
            <span>•</span>
            <span className="capitalize">{detail.depth} depth</span>
          </div>
          <h2 className="mt-1 font-serif text-xl font-semibold text-stone-900 sm:text-2xl">
            {detail.query_text}
          </h2>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-stone-200 bg-stone-50 px-3.5 py-2">
          <span className="text-xs font-medium text-stone-500">Progress</span>
          <div className="h-2 w-24 overflow-hidden rounded-full bg-stone-200">
            <div
              className="h-full rounded-full bg-teal-700 transition-all duration-500"
              style={{ width: `${Math.min(100, detail.progress_percent)}%` }}
            />
          </div>
          <span className="font-mono text-xs font-semibold text-stone-800">
            {detail.progress_percent}%
          </span>
        </div>
      </div>

      {/* Stepper */}
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-7">
        {WORKFLOW_STAGES.map((stage, idx) => {
          const isDone = idx < currentIndex || detail.status === "completed";
          const isActive = idx === currentIndex && detail.status !== "completed" && detail.status !== "failed";
          return (
            <div
              key={stage.key}
              className={`rounded-xl border p-3 transition ${
                isDone
                  ? "border-emerald-200 bg-emerald-50/70"
                  : isActive
                  ? "border-teal-600 bg-teal-50/70"
                  : "border-stone-200/80 bg-stone-50/50 opacity-65"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] text-stone-500">0{idx + 1}</span>
                {isDone ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                ) : isActive ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-teal-700" />
                ) : (
                  <span className="h-2 w-2 rounded-full bg-stone-300" />
                )}
              </div>
              <p className="mt-1.5 text-xs font-medium text-stone-800">{stage.label}</p>
            </div>
          );
        })}
      </div>

      {detail.status === "failed" && detail.error_message && (
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
          <div>
            <p className="text-xs font-semibold">Research run stopped</p>
            <p className="mt-0.5 text-xs text-red-800">{detail.error_message}</p>
          </div>
        </div>
      )}

      {/* Human Approval Gate */}
      {detail.status === "awaiting_approval" && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="rounded-lg bg-amber-100 p-2 text-amber-800">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-sm font-semibold text-stone-900">
                  Review findings before writing the final report
                </h3>
                <p className="mt-0.5 text-xs text-stone-600">
                  Check the collected sources and verification results below, then approve or request a revision.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 text-[11px] font-medium">
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-emerald-800">
                {verifiedCount} verified
              </span>
              <span className="rounded-full border border-amber-200 bg-amber-100/70 px-2.5 py-0.5 text-amber-900">
                {conflictingCount} conflicting
              </span>
              <span className="rounded-full border border-red-200 bg-red-50 px-2.5 py-0.5 text-red-800">
                {unsupportedCount} unsupported
              </span>
            </div>
          </div>

          <div className="mt-4 space-y-3">
            <textarea
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              rows={2}
              placeholder="Optional notes for the final report or revision (e.g., 'Include more comparison on latency')..."
              className="w-full rounded-xl border border-stone-300 bg-white px-3.5 py-2.5 text-xs text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
            />
            <div className="flex flex-wrap items-center gap-3">
              <button
                disabled={submittingApproval}
                onClick={() => onApprove("approve", feedback)}
                className="flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2 text-xs font-medium text-white transition hover:bg-teal-800 disabled:opacity-50"
              >
                {submittingApproval ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <ThumbsUp className="h-4 w-4" />
                )}
                Approve & Write Report
              </button>
              <button
                disabled={submittingApproval}
                onClick={() => onApprove("revise", feedback || "Expand analysis and verify edge cases.")}
                className="flex items-center gap-2 rounded-lg border border-stone-300 bg-white px-4 py-2 text-xs font-medium text-stone-700 transition hover:bg-stone-50 disabled:opacity-50"
              >
                <RotateCcw className="h-4 w-4" />
                Request Revision
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
