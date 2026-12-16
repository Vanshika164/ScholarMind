"""Generated report retrieval and Markdown / PDF export routes."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import GeneratedReport, ResearchProject, ResearchQuery, User
from app.db.session import get_db
from app.schemas.report import GeneratedReportResponse
from app.services.report_export import export_report_to_pdf

router = APIRouter(prefix="/reports", tags=["Reports"])


def _get_owned_report_and_query(query_id: str, user_id: str, db: Session):
    query = (
        db.query(ResearchQuery)
        .join(ResearchProject, ResearchQuery.project_id == ResearchProject.id)
        .filter(ResearchQuery.id == query_id, ResearchProject.user_id == user_id)
        .first()
    )
    if not query:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found.")
    report = db.query(GeneratedReport).filter(GeneratedReport.query_id == query_id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report has not been generated yet for this research run.",
        )
    return query, report


def _build_references(query: ResearchQuery):
    sources = [s for s in query.sources if not s.is_duplicate]
    return [
        {
            "number": idx,
            "id": s.id,
            "title": s.title,
            "url": s.url,
            "provider": s.provider,
            "source_type": s.source_type,
            "published_date": s.published_date,
            "authors": s.authors or [],
            "credibility_score": s.credibility_score,
        }
        for idx, s in enumerate(sources, start=1)
    ]


@router.get("/{query_id}", response_model=GeneratedReportResponse)
def get_report(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch the 11-section generated report with references."""
    query, report = _get_owned_report_and_query(query_id, current_user.id, db)
    resp = GeneratedReportResponse.model_validate(report)
    resp.references = _build_references(query)
    return resp


@router.get("/{query_id}/export/markdown")
def download_markdown(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the generated research report as a Markdown (.md) file."""
    _, report = _get_owned_report_and_query(query_id, current_user.id, db)
    filename = f"research_report_{query_id[:8]}.md"
    return Response(
        content=report.markdown_content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{query_id}/export/pdf")
def download_pdf(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the generated research report as a formatted PDF document."""
    query, report = _get_owned_report_and_query(query_id, current_user.id, db)
    pdf_path = Path(report.pdf_path) if report.pdf_path else None
    if not pdf_path or not pdf_path.exists():
        pdf_path = export_report_to_pdf(
            query_id=query.id,
            title=report.title,
            sections=report.sections_json,
            references=_build_references(query),
        )
        report.pdf_path = str(pdf_path)
        db.commit()

    filename = f"research_report_{query_id[:8]}.pdf"
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=filename,
    )
