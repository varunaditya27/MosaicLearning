"""Clean page text from one NCERT chapter PDF, with the page numbers printed in the book."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import mode

import pymupdf

# Lines the printer puts on every page: the reprint stamp, InDesign file names and their time stamps.
NOISE = re.compile(r"^(Reprint \d{4}-\d{2}|.*\.indd.*|\d{1,2}/\d{1,2}/\d{4}.*|Chapter \d+)$")
# PDF text splits ligatures ("reﬂ ect"), so the space after a ligature is dropped before NFKC turns it into letters.
LIGATURE_GAP = re.compile(r"([ﬀ-ﬆ]) ")
PRIVATE_USE = re.compile(r"[-\x80-\x9f]")


@dataclass(frozen=True)
class Page:
    number: int  # as printed in the book
    text: str


def _clean(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", LIGATURE_GAP.sub(r"\1", text))
    return [line.strip() for line in PRIVATE_USE.sub("", text).splitlines()]


def _printed_offset(raw: list[list[str]]) -> int:
    """The book's page number minus the PDF page index. Running headers carry the number as a line of its own near the
    top or bottom; the most common difference wins, so a chapter number or a table value does not mislead it."""
    offsets = [int(line) - i for i, lines in enumerate(raw) for line in lines[:3] + lines[-3:] if line.isdigit() and int(line) > i]
    return mode(offsets) if offsets else 1


def read_pages(path: Path) -> list[Page]:
    raw = [[line for line in _clean(page.get_text()) if line] for page in pymupdf.open(path)]
    offset = _printed_offset(raw)
    # A short line that repeats on several pages is a running header or footer ("Science", the chapter title).
    repeats = Counter(line for lines in raw for line in set(lines) if len(line) <= 60)
    headers = {line for line, n in repeats.items() if n >= 3 and not line.startswith(("Fig", "Activity", "Table"))}
    pages = []
    for i, lines in enumerate(raw):
        kept = [
            line for line in lines
            if line not in headers and not NOISE.match(line) and not line.isdigit() and len(line) > 2
        ]
        pages.append(Page(number=i + offset, text="\n".join(kept)))
    return pages
