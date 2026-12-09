"""Find datasheet evidence and render the original PDF pages for review."""

from __future__ import annotations

import re
from pathlib import Path

import pymupdf

PATTERNS = {
    "pin": re.compile(r"\bpin(?:s|out|outs)?\b", re.I),
    "package": re.compile(r"\bpackag(?:e|es|ing)\b", re.I),
    "outline": re.compile(r"\boutlines?\b", re.I),
    "dimension": re.compile(r"\bdimension(?:s|al)?\b", re.I),
    "land pattern": re.compile(r"\bland[- ]patterns?\b", re.I),
    "footprint": re.compile(r"\bfootprints?\b", re.I),
    "mechanical": re.compile(r"\bmechanical\b", re.I),
}


def scan_pdf(path: str | Path, *, max_excerpts_per_page: int = 7) -> dict:
    """Return keyword evidence using 1-based physical PDF page numbers."""
    if max_excerpts_per_page < 1:
        raise ValueError("max_excerpts_per_page must be positive")
    source_pages: dict[str, list[int]] = {keyword: [] for keyword in PATTERNS}
    matches, pages_without_text = [], []
    with pymupdf.open(path) as document:
        for number, page in enumerate(document, start=1):
            content = " ".join(page.get_text(sort=True).split())
            if not content:
                pages_without_text.append(number)
                continue
            positions = {}
            for keyword, pattern in PATTERNS.items():
                match = pattern.search(content)
                if match:
                    source_pages[keyword].append(number)
                    positions[keyword] = match
            if not positions:
                continue
            excerpts = []
            included = set()
            for match in list(positions.values())[:max_excerpts_per_page]:
                start, end = max(0, match.start() - 55), min(len(content), match.end() + 90)
                excerpt = content[start:end].strip()
                if excerpt not in included:
                    included.add(excerpt)
                    excerpts.append(excerpt)
            matches.append({
                "source_page": number, "page_label": page.get_label() or None,
                "keywords": list(positions), "excerpts": excerpts,
            })
        metadata = document.metadata
        return {"datasheet_file": str(path), "title": metadata.get("title") or None,
                "page_count": len(document), "source_pages": source_pages, "matches": matches,
                "pages_without_text": pages_without_text}


def render_page(path: str | Path, page_number: int, output: str | Path, *, dpi: int = 300) -> Path:
    """Render a 1-based PDF page as a full-color PNG."""
    if dpi < 1:
        raise ValueError("dpi must be positive")
    output = Path(output)
    if output.suffix.lower() != ".png":
        raise ValueError("page render path must end with .png")
    with pymupdf.open(path) as document:
        if not 1 <= page_number <= len(document):
            raise ValueError(f"source page must be within 1–{len(document)}")
        image = document[page_number - 1].get_pixmap(dpi=dpi, alpha=False)
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output)
    return output
