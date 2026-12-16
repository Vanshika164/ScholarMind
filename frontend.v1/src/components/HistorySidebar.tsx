import { Folder, Plus, Trash2 } from "lucide-react";
import type { ResearchProject } from "../types/research";

interface HistorySidebarProps {
  projects: ResearchProject[];
  activeQueryId: string | null;
  onSelectQuery: (queryId: string) => void;
  onNewResearch: () => void;
  onDeleteQuery: (queryId: string) => void;
}

const STATUS_BADGE: Record<string, string> = {
  completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  awaiting_approval: "bg-amber-50 text-amber-800 border-amber-200",
  running: "bg-teal-50 text-teal-800 border-teal-200",
  queued: "bg-stone-100 text-stone-700 border-stone-200",
  failed: "bg-red-50 text-red-700 border-red-200",
};

export function HistorySidebar({
  projects,
  activeQueryId,
  onSelectQuery,
  onNewResearch,
  onDeleteQuery,
}: HistorySidebarProps) {
  return (
    <aside className="paper-card flex h-full flex-col rounded-2xl p-4">
      <div className="mb-4 flex items-center justify-between border-b border-stone-100 pb-3">
        <h2 className="text-sm font-semibold text-stone-900">Research History</h2>
        <button
          onClick={onNewResearch}
          className="flex items-center gap-1 rounded-lg bg-teal-700 px-2.5 py-1.5 text-xs font-medium text-white transition hover:bg-teal-800"
        >
          <Plus className="h-3.5 w-3.5" />
          New
        </button>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto pr-1">
        {projects.length === 0 ? (
          <div className="rounded-xl border border-dashed border-stone-200 p-5 text-center text-xs text-stone-500">
            Your saved research runs will appear here.
          </div>
        ) : (
          projects.map((project) => (
            <div key={project.id} className="space-y-1.5">
              <div className="flex items-center gap-1.5 px-1 text-[11px] font-medium text-stone-500">
                <Folder className="h-3 w-3 text-stone-400" />
                <span className="truncate">{project.title}</span>
              </div>
              {project.queries.map((q) => {
                const isActive = q.id === activeQueryId;
                const badge = STATUS_BADGE[q.status] || STATUS_BADGE.queued;
                return (
                  <div
                    key={q.id}
                    className={`group flex items-start justify-between gap-2 rounded-xl border p-2.5 transition ${
                      isActive
                        ? "border-teal-700/40 bg-teal-50/60"
                        : "border-stone-200/80 bg-white hover:border-stone-300 hover:bg-stone-50"
                    }`}
                  >
                    <button
                      onClick={() => onSelectQuery(q.id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="line-clamp-2 text-xs font-medium text-stone-800">
                        {q.query_text}
                      </p>
                      <div className="mt-2 flex items-center gap-2">
                        <span className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${badge}`}>
                          {q.status.replace("_", " ")}
                        </span>
                        <span className="text-[10px] text-stone-400">
                          {new Date(q.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteQuery(q.id);
                      }}
                      className="rounded p-1 text-stone-400 opacity-0 transition hover:bg-red-50 hover:text-red-600 group-hover:opacity-100"
                      title="Delete research run"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          ))
        )}
      </div>
    </aside>
  );
}
