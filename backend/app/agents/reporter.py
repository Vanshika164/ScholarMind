"""Agent F: Academic Report Generation Agent (11-section report + MD/PDF)."""

from typing import Any, Dict, List, Optional

from langchain_core.language_models.chat_models import BaseChatModel

from app.agents.state import ReportSectionsOutput, ResearchState
from app.services.llm import invoke_structured_llm
from app.services.report_export import export_report_to_pdf, render_markdown_report

REPORTER_SYSTEM_PROMPT = """You are an Academic Research Author writing a rigorous, publication-grade research report.
Using ONLY the provided verified/conflicting findings, analysis, plan, and numbered source references:
1. Write all required report sections with rich analytical depth and clear academic prose.
2. Cite sources inline using bracketed numbers like [1], [2] matching the provided reference list.
3. Explicitly note any conflicting findings or unsupported claims as unverified/contested — NEVER present unsupported statements as verified facts.
4. Ensure Comparative Analysis contrasts sources/methods concretely."""


def run_reporter_agent(
    state: ResearchState,
    llm: Optional[BaseChatModel] = None,
) -> Dict[str, Any]:
    """Generate the 11-section research report in Markdown and PDF formats."""
    query_id = state["query_id"]
    query_text = state["query_text"]
    plan = state.get("plan") or {}
    analysis = state.get("analysis") or {}
    findings = state.get("findings") or []
    sources = [s for s in (state.get("sources") or []) if not s.get("is_duplicate")]

    source_id_to_num: Dict[str, int] = {}
    references: List[Dict[str, Any]] = []
    for idx, src in enumerate(sources, start=1):
        source_id_to_num[src["id"]] = idx
        references.append(
            {
                "number": idx,
                "id": src["id"],
                "title": src["title"],
                "url": src["url"],
                "provider": src["provider"],
                "source_type": src["source_type"],
                "published_date": src.get("published_date"),
                "authors": src.get("authors") or [],
                "credibility_score": src.get("credibility_score", 0.75),
            }
        )

    ref_text = "\n".join(
        f"[{r['number']}] {r['title']} ({r.get('published_date') or 'n.d.'}) - {r['url']}"
        for r in references
    ) or "No external sources."

    findings_text = "\n".join(
        f"- [{f['verification_status'].upper()} | conf={f['confidence_score']}] "
        f"{f['claim']} — {f['summary']} "
        f"Citations: {[source_id_to_num[sid] for sid in f.get('citation_source_ids', []) if sid in source_id_to_num]}"
        + (f" | Conflicts: {f['conflict_notes']}" if f.get("conflict_notes") else "")
        for f in findings
    )

    feedback = state.get("human_feedback") or ""
    feedback_clause = f"\nHuman Reviewer Approval Notes: {feedback}" if feedback else ""

    user_prompt = (
        f"Research Query: {query_text}\n"
        f"Refined Topic: {plan.get('refined_topic', query_text)}\n"
        f"Research Objectives: {plan.get('research_objectives', [])}\n"
        f"Methodology Outline: {plan.get('methodology_outline', '')}\n"
        f"Executive Analysis Summary: {analysis.get('executive_summary', '')}\n"
        f"Comparative Insights: {analysis.get('comparative_insights', '')}\n"
        f"Advantages: {analysis.get('advantages', [])}\n"
        f"Limitations: {analysis.get('limitations', [])}\n"
        f"Research Gaps: {analysis.get('research_gaps', [])}\n"
        f"{feedback_clause}\n\n"
        f"Fact-Checked Findings:\n{findings_text}\n\n"
        f"Numbered Source References:\n{ref_text}"
    )

    sections_model = invoke_structured_llm(
        system_prompt=REPORTER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ReportSectionsOutput,
        llm=llm,
        temperature=0.25,
    )

    sections_dict = sections_model.model_dump()
    title = sections_dict.pop("title")
    markdown = render_markdown_report(title=title, sections=sections_dict, references=references)
    pdf_path = export_report_to_pdf(
        query_id=query_id,
        title=title,
        sections=sections_dict,
        references=references,
    )

    return {
        "report": {
            "title": title,
            "sections_json": sections_dict,
            "markdown_content": markdown,
            "pdf_path": str(pdf_path),
            "citation_count": len(references),
            "references": references,
        }
    }
