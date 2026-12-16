import { useState } from "react";
import { BookOpenCheck, Code2, Download, ExternalLink, FileText, Loader2 } from "lucide-react";
import { api } from "../api/client";
import type { GeneratedReport } from "../types/research";

const SECTION_LABELS: { key: string; title: string }[] = [
  { key: "abstract", title: "1. Abstract" },
  { key: "introduction", title: "2. Introduction" },
  { key: "research_objectives", title: "3. Research Objectives" },
  { key: "literature_review", title: "4. Literature Review" },
  { key: "methodology", title: "5. Methodology" },
  { key: "key_findings", title: "6. Key Findings" },
  { key: "comparative_analysis", title: "7. Comparative Analysis" },
  { key: "challenges_and_limitations", title: "8. Challenges and Limitations" },
  { key: "future_scope", title: "9. Future Scope" },
  { key: "conclusion", title: "10. Conclusion" },
];

export function ReportViewer({ report }: { report: GeneratedReport }) {
  const [viewMode, setViewMode] = useState<"formatted" | "markdown">("formatted");
  const [downloading, setDownloading] = useState<"pdf" | "markdown" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDownload = async (format: "pdf" | "markdown") => {
    setError(null);
    setDownloading(format);
    try {
      await api.downloadExport(report.query_id, format);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed.");
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="paper-card overflow-hidden rounded-2xl">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-stone-200 bg-[#FAF8F3] p-6 sm:p-8">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-teal-700/20 bg-white px-2.5 py-0.5 text-[11px] font-medium text-teal-800">
            <BookOpenCheck className="h-3.5 w-3.5" />
            Final Academic Report
          </div>
          <h2 className="mt-2 font-serif text-2xl font-semibold tracking-tight text-stone-900 sm:text-3xl">
            {report.title}
          </h2>
          <p className="mt-1.5 text-xs text-stone-500">
            {report.citation_count} verified references • Generated{" "}
            {new Date(report.created_at).toLocaleString()}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-lg border border-stone-200 bg-white p-0.5 text-xs shadow-sm">
            <button
              onClick={() => setViewMode("formatted")}
              className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium transition ${
                viewMode === "formatted"
                  ? "bg-stone-900 text-white"
                  : "text-stone-600 hover:text-stone-900"
              }`}
            >
              <FileText className="h-3.5 w-3.5" />
              Reader
            </button>
            <button
              onClick={() => setViewMode("markdown")}
              className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium transition ${
                viewMode === "markdown"
                  ? "bg-stone-900 text-white"
                  : "text-stone-600 hover:text-stone-900"
              }`}
            >
              <Code2 className="h-3.5 w-3.5" />
              Markdown
            </button>
          </div>

          <button
            disabled={downloading !== null}
            onClick={() => handleDownload("markdown")}
            className="flex items-center gap-1.5 rounded-lg border border-stone-200 bg-white px-3.5 py-2 text-xs font-medium text-stone-700 shadow-sm transition hover:bg-stone-50 disabled:opacity-50"
          >
            {downloading === "markdown" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            Export .MD
          </button>

          <button
            disabled={downloading !== null}
            onClick={() => handleDownload("pdf")}
            className="flex items-center gap-1.5 rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-teal-800 disabled:opacity-50"
          >
            {downloading === "pdf" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            Download PDF
          </button>
        </div>
      </div>

      <div className="p-6 sm:p-8">
        {error && (
          <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-800">
            {error}
          </div>
        )}

        {viewMode === "markdown" ? (
          <pre className="max-h-[680px] overflow-auto rounded-xl border border-stone-200 bg-stone-900 p-5 font-mono text-xs leading-relaxed text-stone-100">
            {report.markdown_content}
          </pre>
        ) : (
          <div className="grid gap-8 lg:grid-cols-[220px_1fr]">
            <nav className="hidden lg:block">
              <div className="sticky top-24 space-y-1 rounded-xl border border-stone-200 bg-[#FAF9F5] p-3">
                <p className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-wider text-stone-400">
                  Contents
                </p>
                {SECTION_LABELS.map((sec) => (
                  <a
                    key={sec.key}
                    href={`#section-${sec.key}`}
                    className="block rounded-lg px-2.5 py-1.5 text-xs text-stone-600 transition hover:bg-white hover:text-teal-800"
                  >
                    {sec.title}
                  </a>
                ))}
                <a
                  href="#section-references"
                  className="block rounded-lg px-2.5 py-1.5 text-xs text-stone-600 transition hover:bg-white hover:text-teal-800"
                >
                  11. References
                </a>
              </div>
            </nav>

            <article className="space-y-8 rounded-2xl border border-stone-100 bg-[#FCFBF8] p-6 sm:p-8">
              {SECTION_LABELS.map((sec) => (
                <section key={sec.key} id={`section-${sec.key}`} className="scroll-mt-24">
                  <h3 className="font-serif text-xl font-semibold text-stone-900">{sec.title}</h3>
                  <div className="mt-2.5 whitespace-pre-line text-[15px] leading-7 text-stone-700">
                    {report.sections_json[sec.key] || "No content generated for this section."}
                  </div>
                </section>
              ))}

              <section id="section-references" className="scroll-mt-24 border-t border-stone-200 pt-6">
                <h3 className="font-serif text-xl font-semibold text-stone-900">11. References</h3>
                <ol className="mt-4 space-y-3 text-xs text-stone-700">
                  {report.references.map((ref) => (
                    <li key={ref.id} className="rounded-xl border border-stone-200 bg-white p-3.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono font-semibold text-teal-800">[{ref.number}]</span>
                        <span className="rounded bg-stone-100 px-2 py-0.5 text-[10px] uppercase text-stone-600">
                          {ref.provider.replace("_", " ")}
                        </span>
                        {ref.published_date && (
                          <span className="font-mono text-[10px] text-stone-400">{ref.published_date}</span>
                        )}
                      </div>
                      <p className="mt-1.5 text-sm font-medium text-stone-900">
                        {ref.authors.length > 0 && (
                          <span className="text-stone-600">{ref.authors.join(", ")}. </span>
                        )}
                        {ref.title}
                      </p>
                      <a
                        href={ref.url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 inline-flex items-center gap-1 break-all text-teal-700 hover:underline"
                      >
                        {ref.url}
                        <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </li>
                  ))}
                </ol>
              </section>
            </article>
          </div>
        )}
      </div>
    </div>
  );
}
