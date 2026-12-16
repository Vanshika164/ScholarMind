import { useMemo, useState } from "react";
import { BookOpen, Calendar, ExternalLink, Filter, Search } from "lucide-react";
import type { CollectedSource, ExtractedDocumentSummary } from "../types/research";

interface SourcesPanelProps {
  sources: CollectedSource[];
  documents: ExtractedDocumentSummary[];
}

const PROVIDER_STYLE: Record<string, string> = {
  arxiv: "bg-blue-50 text-blue-800 border-blue-200",
  tavily: "bg-teal-50 text-teal-800 border-teal-200",
  semantic_scholar: "bg-amber-50 text-amber-800 border-amber-200",
};

export function SourcesPanel({ sources, documents }: SourcesPanelProps) {
  const [providerFilter, setProviderFilter] = useState<string>("all");
  const [searchTerm, setSearchTerm] = useState("");

  const docMap = useMemo(() => {
    const map: Record<string, ExtractedDocumentSummary> = {};
    documents.forEach((d) => {
      map[d.source_id] = d;
    });
    return map;
  }, [documents]);

  const filtered = useMemo(() => {
    return sources.filter((s) => {
      if (providerFilter !== "all" && s.provider !== providerFilter) return false;
      if (searchTerm.trim()) {
        const q = searchTerm.toLowerCase();
        return (
          s.title.toLowerCase().includes(q) ||
          s.url.toLowerCase().includes(q) ||
          s.snippet.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [sources, providerFilter, searchTerm]);

  return (
    <div className="paper-card rounded-2xl p-6">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 border-b border-stone-100 pb-4">
        <div>
          <h3 className="text-base font-semibold text-stone-900">Collected Sources & Literature</h3>
          <p className="text-xs text-stone-500">
            Web articles, arXiv preprints, and Semantic Scholar papers indexed for this report
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-stone-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search sources..."
              className="rounded-lg border border-stone-200 bg-white py-1.5 pl-8 pr-3 text-xs text-stone-900 placeholder-stone-400 focus:border-teal-700 focus:outline-none"
            />
          </div>
          <div className="flex items-center gap-1.5 rounded-lg border border-stone-200 bg-white px-2.5 py-1.5">
            <Filter className="h-3.5 w-3.5 text-stone-400" />
            <select
              value={providerFilter}
              onChange={(e) => setProviderFilter(e.target.value)}
              className="bg-transparent text-xs text-stone-700 focus:outline-none"
            >
              <option value="all">All Providers</option>
              <option value="tavily">Tavily Web</option>
              <option value="arxiv">arXiv</option>
              <option value="semantic_scholar">Semantic Scholar</option>
            </select>
          </div>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="rounded-xl border border-dashed border-stone-200 p-8 text-center text-xs text-stone-500">
          No matching sources found.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {filtered.map((src, idx) => {
            const doc = docMap[src.id];
            const providerStyle = PROVIDER_STYLE[src.provider] || "bg-stone-100 text-stone-700 border-stone-200";
            return (
              <div
                key={src.id}
                className={`rounded-xl border p-4 transition ${
                  src.is_duplicate
                    ? "border-stone-200 bg-stone-50/50 opacity-60"
                    : "paper-card-hover bg-white"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded-md bg-stone-100 px-2 py-0.5 font-mono text-[10px] font-semibold text-stone-700">
                      #{idx + 1}
                    </span>
                    <span className={`rounded-md border px-2 py-0.5 text-[10px] font-semibold uppercase ${providerStyle}`}>
                      {src.provider.replace("_", " ")}
                    </span>
                    <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[10px] text-stone-600">
                      {src.source_type}
                    </span>
                    {src.is_duplicate && (
                      <span className="rounded-md bg-amber-50 px-2 py-0.5 text-[10px] text-amber-800">
                        duplicate
                      </span>
                    )}
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-medium text-emerald-700">
                    {Math.round(src.credibility_score * 100)}% trust
                  </span>
                </div>

                <a
                  href={src.url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2.5 flex items-start gap-1.5 text-sm font-semibold text-stone-900 hover:text-teal-700"
                >
                  <span className="line-clamp-2 flex-1">{src.title}</span>
                  <ExternalLink className="mt-0.5 h-3.5 w-3.5 shrink-0 text-stone-400" />
                </a>

                {src.authors.length > 0 && (
                  <p className="mt-1 flex items-center gap-1 text-[11px] text-stone-500">
                    <BookOpen className="h-3 w-3 shrink-0" />
                    <span className="truncate">{src.authors.join(", ")}</span>
                  </p>
                )}

                <p className="mt-2 line-clamp-3 text-xs leading-relaxed text-stone-600">{src.snippet}</p>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-stone-100 pt-2 text-[11px] text-stone-400">
                  <span className="flex items-center gap-1">
                    <Calendar className="h-3 w-3" />
                    {src.published_date || "Date n/a"}
                  </span>
                  {doc && (
                    <span className="font-mono text-stone-500">
                      {doc.word_count} words • {doc.chunk_count} passages ({doc.extraction_method})
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
