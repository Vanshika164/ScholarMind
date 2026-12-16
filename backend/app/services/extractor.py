"""Content extraction, cleaning, and deduplication for HTML pages and PDFs."""

import hashlib
import io
import re
from dataclasses import dataclass
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.core.logging import logger
from app.services.search_tools import SearchHit


@dataclass
class ExtractedContent:
    """Cleaned, deduplicable document text and metadata."""

    cleaned_text: str
    word_count: int
    content_hash: str
    extraction_method: str  # html | pdf | abstract_fallback


def clean_text(raw: str) -> str:
    """Normalize whitespace, strip control characters, and condense blank lines."""
    text = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]", " ", raw)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def compute_content_hash(text: str) -> str:
    """Compute SHA-256 fingerprint of normalized lowercase text for deduplication."""
    normalized = " ".join(text.lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def extract_text_from_html(html: str) -> str:
    """Extract main readable text from raw HTML while removing boilerplate tags."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()

    main = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = [p.get_text(" ", strip=True) for p in main.find_all(["p", "h1", "h2", "h3", "li"])]
    joined = "\n\n".join(p for p in paragraphs if len(p) > 25)
    if len(joined) < 200:
        joined = main.get_text(" ", strip=True)
    return clean_text(joined)


def extract_text_from_pdf_bytes(pdf_bytes: bytes, max_pages: int = 18) -> str:
    """Extract text from PDF bytes using PyPDF."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages_text = []
    for page in reader.pages[:max_pages]:
        txt = page.extract_text() or ""
        if txt.strip():
            pages_text.append(txt.strip())
    return clean_text("\n\n".join(pages_text))


class DocumentExtractor:
    """Fetches and cleans content from URLs and PDFs, falling back to verified snippets."""

    def __init__(self, timeout: float = 15.0, max_bytes: int = 8_000_000) -> None:
        self.timeout = timeout
        self.max_bytes = max_bytes

    def extract_for_hit(self, hit: SearchHit) -> Optional[ExtractedContent]:
        """Extract clean text from a SearchHit's PDF or webpage, or fallback to snippet."""
        headers = {
            "User-Agent": "ScholarMind-ResearchAgent/1.0 (+https://github.com/scholarmind)"
        }
        target_url = hit.pdf_url or hit.url

        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True, headers=headers) as client:
                resp = client.get(target_url)
                if resp.status_code == 200 and len(resp.content) <= self.max_bytes:
                    content_type = resp.headers.get("content-type", "").lower()
                    if "pdf" in content_type or target_url.lower().endswith(".pdf"):
                        text = extract_text_from_pdf_bytes(resp.content)
                        if len(text) >= 120:
                            return ExtractedContent(
                                cleaned_text=text[:25000],
                                word_count=len(text.split()),
                                content_hash=compute_content_hash(text[:5000]),
                                extraction_method="pdf",
                            )
                    elif "html" in content_type or "text" in content_type:
                        text = extract_text_from_html(resp.text)
                        if len(text) >= 120:
                            return ExtractedContent(
                                cleaned_text=text[:25000],
                                word_count=len(text.split()),
                                content_hash=compute_content_hash(text[:5000]),
                                extraction_method="html",
                            )
        except Exception as exc:
            logger.debug("Fetch extraction failed for %s: %s", target_url, exc)

        fallback = clean_text(f"{hit.title}\n\n{hit.snippet}")
        if len(fallback) < 40:
            return None
        return ExtractedContent(
            cleaned_text=fallback,
            word_count=len(fallback.split()),
            content_hash=compute_content_hash(fallback),
            extraction_method="abstract_fallback",
        )
