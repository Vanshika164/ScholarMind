"""Tests for search canonicalization, HTML/PDF extraction, and content deduplication."""

from pathlib import Path

from app.services.extractor import (
    compute_content_hash,
    extract_text_from_html,
    extract_text_from_pdf_bytes,
)
from app.services.report_export import export_report_to_pdf
from app.services.search_tools import SearchHit


def test_canonical_url_normalization():
    hit_a = SearchHit(
        url="https://www.arxiv.org/abs/2401.00001/?ref=home#top",
        title="Paper",
        snippet="Abstract",
        provider="arxiv",
        source_type="paper",
    )
    hit_b = SearchHit(
        url="https://arxiv.org/abs/2401.00001",
        title="Paper",
        snippet="Abstract",
        provider="arxiv",
        source_type="paper",
    )
    assert hit_a.canonical_url == hit_b.canonical_url


def test_html_extraction_removes_boilerplate():
    html = """
    <html>
      <body>
        <nav>Home | About | Login</nav>
        <article>
          <h1>Autonomous Agents</h1>
          <p>Autonomous research agents decompose complex queries into focused sub-tasks.</p>
          <p>Semantic vector retrieval improves factual accuracy across academic papers.</p>
        </article>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """
    extracted = extract_text_from_html(html)
    assert "Autonomous research agents decompose complex queries" in extracted
    assert "Copyright 2026" not in extracted
    assert "Home | About" not in extracted


def test_pdf_export_and_pypdf_extraction(test_env):
    pdf_path: Path = export_report_to_pdf(
        query_id="test-pdf-extract",
        title="Test Autonomous Research Report",
        sections={
            "abstract": "Dense vector retrieval enhances factual grounding in scientific synthesis.",
            "introduction": "Multi-agent research systems combine planning, search, and verification.",
        },
        references=[
            {
                "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
                "url": "https://arxiv.org/abs/2005.11401",
                "published_date": "2020-05-22",
                "authors": ["Patrick Lewis"],
            }
        ],
    )
    assert pdf_path.exists()
    extracted = extract_text_from_pdf_bytes(pdf_path.read_bytes())
    assert "Dense vector retrieval enhances factual grounding" in extracted
    assert compute_content_hash("Hello   World") == compute_content_hash("hello world")
