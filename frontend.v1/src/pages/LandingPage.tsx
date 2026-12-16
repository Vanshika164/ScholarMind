import { useState } from "react";
import {
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  Compass,
  Database,
  FileCheck2,
  GitMerge,
  Globe2,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { ThreeHeroScene } from "../components/ThreeHeroScene";

interface LandingPageProps {
  onGetStarted: () => void;
}

const AGENTS = [
  {
    num: "01",
    icon: Compass,
    title: "Planning & Task Breakdown",
    desc: "Turns broad questions into clear research objectives and focused sub-questions.",
    tint: "bg-teal-50 text-teal-800 border-teal-200/70",
  },
  {
    num: "02",
    icon: Globe2,
    title: "Web & Academic Search",
    desc: "Searches Tavily, arXiv, and Semantic Scholar together, capturing URLs, authors, and dates.",
    tint: "bg-blue-50 text-blue-800 border-blue-200/70",
  },
  {
    num: "03",
    icon: Database,
    title: "Extraction & Indexing",
    desc: "Cleans HTML pages and PDFs via PyPDF, removes duplicates, and indexes passages in FAISS.",
    tint: "bg-amber-50 text-amber-800 border-amber-200/70",
  },
  {
    num: "04",
    icon: GitMerge,
    title: "Cross-Source Synthesis",
    desc: "Summarizes findings, compares competing methods, and surfaces limitations and open gaps.",
    tint: "bg-emerald-50 text-emerald-800 border-emerald-200/70",
  },
  {
    num: "05",
    icon: ShieldCheck,
    title: "Claim Verification",
    desc: "Checks every claim against retrieved passages and flags conflicting or unsupported points.",
    tint: "bg-rose-50 text-rose-800 border-rose-200/70",
  },
  {
    num: "06",
    icon: BookOpenCheck,
    title: "Structured Report Writing",
    desc: "Pauses for your review, then writes an 11-section report exportable as PDF and Markdown.",
    tint: "bg-stone-100 text-stone-800 border-stone-200",
  },
];

const PIPELINE_STEPS = [
  {
    id: "01",
    name: "Plan",
    summary: "Clarifies your question and splits it into 3–6 focused research subtasks.",
  },
  {
    id: "02",
    name: "Search",
    summary: "Queries Tavily Web, arXiv Preprints, and Semantic Scholar with retry fallback.",
  },
  {
    id: "03",
    name: "Collect & Index",
    summary: "Extracts clean text from pages and PDFs, deduplicates hashes, and indexes in FAISS.",
  },
  {
    id: "04",
    name: "Analyze & Verify",
    summary: "Synthesizes cross-source patterns and verifies every claim against vector passages.",
  },
  {
    id: "05",
    name: "Human Review",
    summary: "Pauses so you can inspect the evidence, add guidance, approve, or request revisions.",
  },
  {
    id: "06",
    name: "Report & Q&A",
    summary: "Generates an 11-section PDF/Markdown report and unlocks citation-grounded chat.",
  },
];

export function LandingPage({ onGetStarted }: LandingPageProps) {
  const [activeStep, setActiveStep] = useState(0);

  return (
    <div>
      {/* Hero */}
      <section className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-14 sm:px-6 lg:grid-cols-[1.08fr_0.92fr] lg:py-20">
        <div className="space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-700/20 bg-white px-3.5 py-1.5 text-xs font-medium text-teal-800 shadow-sm">
            <Sparkles className="h-3.5 w-3.5 text-amber-600" />
            Autonomous literature review & citation verification
          </div>

          <h1 className="font-serif text-4xl font-semibold tracking-tight text-stone-900 sm:text-5xl lg:text-[56px] lg:leading-[1.08]">
            Research that{" "}
            <span className="italic text-teal-800 underline decoration-amber-400/70 decoration-2 underline-offset-4">
              plans, verifies,
            </span>{" "}
            and cites its own work.
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-stone-600 sm:text-lg">
            ScholarMind works like a careful research assistant—not a quick chatbot. It breaks your topic
            into subtasks, reads web articles and academic PDFs, audits every claim against real
            evidence, pauses for your sign-off, and writes a complete 11-section report.
          </p>

          <div className="flex flex-wrap items-center gap-4 pt-1">
            <button
              onClick={onGetStarted}
              className="flex items-center gap-2 rounded-xl bg-teal-700 px-6 py-3.5 text-sm font-semibold text-white shadow-md shadow-teal-900/15 transition hover:-translate-y-0.5 hover:bg-teal-800"
            >
              Open Research Workspace
              <ArrowRight className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2 rounded-xl border border-stone-200 bg-white px-4 py-3 text-xs font-medium text-stone-700 shadow-sm">
              <FileCheck2 className="h-4 w-4 text-teal-700" />
              Tavily • arXiv • Semantic Scholar • PDF Export
            </div>
          </div>

          {/* Warm editorial highlights */}
          <div className="grid grid-cols-3 gap-3 pt-2 sm:max-w-lg">
            <div className="paper-card rounded-xl p-3.5">
              <div className="font-serif text-xl font-semibold text-teal-800">6 Stages</div>
              <div className="mt-0.5 text-[11px] text-stone-500">LangGraph workflow</div>
            </div>
            <div className="paper-card rounded-xl p-3.5">
              <div className="font-serif text-xl font-semibold text-stone-900">FAISS RAG</div>
              <div className="mt-0.5 text-[11px] text-stone-500">Claim-level audit</div>
            </div>
            <div className="paper-card rounded-xl p-3.5">
              <div className="font-serif text-xl font-semibold text-amber-700">11 Sections</div>
              <div className="mt-0.5 text-[11px] text-stone-500">PDF & Markdown</div>
            </div>
          </div>
        </div>

        {/* 3D Map Card */}
        <div className="paper-card relative h-[430px] overflow-hidden rounded-3xl p-2.5">
          <div className="h-full w-full overflow-hidden rounded-2xl border border-stone-200/80 bg-gradient-to-br from-[#FCFBF7] to-[#F3F0E8]">
            <ThreeHeroScene />
          </div>
          <div className="pointer-events-none absolute left-6 top-6 rounded-full border border-stone-200/90 bg-white/90 px-3 py-1 text-[11px] font-medium text-stone-700 shadow-sm backdrop-blur-sm">
            3D Citation & Evidence Graph
          </div>
          <div className="pointer-events-none absolute bottom-6 left-6 right-6 flex items-center justify-between rounded-xl border border-stone-200/90 bg-white/95 px-4 py-2.5 text-xs shadow-sm backdrop-blur-sm">
            <span className="font-medium text-stone-800">Connected Sources & Claims</span>
            <span className="text-stone-500">Move cursor to explore</span>
          </div>
        </div>
      </section>

      {/* Interactive Workflow */}
      <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        <div className="paper-card rounded-3xl p-6 sm:p-8">
          <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-teal-700">
                Transparent Process
              </span>
              <h2 className="mt-1 font-serif text-2xl font-semibold text-stone-900 sm:text-3xl">
                How every research study unfolds
              </h2>
            </div>
            <p className="text-xs text-stone-500">Select a stage to inspect what happens</p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            {PIPELINE_STEPS.map((step, idx) => {
              const active = activeStep === idx;
              return (
                <button
                  key={step.id}
                  type="button"
                  onClick={() => setActiveStep(idx)}
                  className={`rounded-2xl border p-4 text-left transition ${
                    active
                      ? "border-teal-700 bg-teal-50/80 shadow-sm"
                      : "border-stone-200 bg-[#FAF9F5] hover:border-stone-300 hover:bg-white"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`font-mono text-xs font-semibold ${
                        active ? "text-teal-800" : "text-stone-400"
                      }`}
                    >
                      {step.id}
                    </span>
                    {active && <CheckCircle2 className="h-4 w-4 text-teal-700" />}
                  </div>
                  <p className="mt-2 text-xs font-semibold text-stone-900">{step.name}</p>
                </button>
              );
            })}
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-teal-700/15 bg-gradient-to-r from-teal-50/60 via-[#FAF9F5] to-amber-50/40 px-5 py-4">
            <div className="text-xs text-stone-700 sm:text-sm">
              <span className="font-semibold text-stone-900">{PIPELINE_STEPS[activeStep].name}: </span>
              {PIPELINE_STEPS[activeStep].summary}
            </div>
            <button
              onClick={onGetStarted}
              className="shrink-0 text-xs font-semibold text-teal-800 hover:underline"
            >
              Try it in workspace →
            </button>
          </div>
        </div>
      </section>

      {/* 6 Capabilities */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="mb-8">
          <span className="text-xs font-semibold uppercase tracking-wider text-amber-700">
            Six Specialized Agents
          </span>
          <h2 className="mt-1 font-serif text-2xl font-semibold text-stone-900 sm:text-3xl">
            Designed for rigor, not guesswork
          </h2>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {AGENTS.map((agent) => {
            const Icon = agent.icon;
            return (
              <div key={agent.title} className="paper-card-hover rounded-2xl p-6">
                <div className="mb-4 flex items-center justify-between">
                  <div className={`inline-flex rounded-xl border p-2.5 ${agent.tint}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="font-mono text-xs text-stone-400">{agent.num}</span>
                </div>
                <h3 className="text-base font-semibold text-stone-900">{agent.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-stone-600">{agent.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Bottom CTA Banner */}
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-4 sm:px-6">
        <div className="paper-card flex flex-wrap items-center justify-between gap-6 rounded-3xl bg-gradient-to-r from-[#FAF8F3] via-white to-teal-50/60 p-8">
          <div>
            <h3 className="font-serif text-2xl font-semibold text-stone-900">
              Ready to run your first autonomous study?
            </h3>
            <p className="mt-1 text-sm text-stone-600">
              Start a topic, review verified evidence, and export a publication-ready PDF.
            </p>
          </div>
          <button
            onClick={onGetStarted}
            className="flex items-center gap-2 rounded-xl bg-teal-700 px-6 py-3 text-sm font-semibold text-white shadow-md shadow-teal-900/15 transition hover:bg-teal-800"
          >
            Launch Workspace
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </section>
    </div>
  );
}
