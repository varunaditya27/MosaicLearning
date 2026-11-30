"""The textbook chapters behind the citations: their PDFs, and how the PDF's pages line up with the page numbers printed
in the book, which is what citations use."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from statistics import mode

SOURCE = re.compile(r"^ncert-cls(\d{1,2})-([a-z]+(?:-[a-z]+)*)-ch(\d{2})$")


def chapter_pdf(raw_dir: Path, source_id: str) -> Path | None:
    """data/raw/class7-science/chapter-03.pdf for ncert-cls7-science-ch03, if that file exists."""
    match = SOURCE.match(source_id)
    if not match:
        return None
    grade, subject, chapter = match.groups()
    path = raw_dir / f"class{int(grade)}-{subject}" / f"chapter-{chapter}.pdf"
    return path if path.is_file() else None


@lru_cache(maxsize=128)
def describe(path: Path) -> dict:
    """Page count, and the number printed on the PDF's first page. Running headers carry the page number on a line of its
    own near the top or bottom; the most common (number minus page index) wins, as in data/ingestion/pdf_text.py."""
    import pymupdf

    with pymupdf.open(path) as doc:
        offsets = []
        for i, page in enumerate(doc):
            lines = [line.strip() for line in page.get_text().splitlines() if line.strip()]
            offsets += [int(line) - i for line in lines[:3] + lines[-3:] if line.isdigit() and int(line) > i]
        return {"page_count": doc.page_count, "first_page": mode(offsets) if offsets else 1}
