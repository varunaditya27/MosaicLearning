"""Split a chapter's pages into overlapping chunks of whole sentences, each with the printed pages it spans."""

from __future__ import annotations

import re
from dataclasses import dataclass

from pdf_text import Page

SENTENCE_END = re.compile(r"(?<=[.?!])\s+(?=[A-Z0-9(“\"'])")
TARGET_WORDS = 200  # about 300 tokens: one idea with its example, small enough that a hit is specific
OVERLAP_SENTENCES = 1  # repeat the last sentence so an idea split at a boundary is still found whole


@dataclass(frozen=True)
class Chunk:
    text: str
    first_page: int
    last_page: int


def sentences(pages: list[Page]) -> list[tuple[str, int]]:
    """Every sentence with the page it starts on. PDF lines break mid-sentence, so lines are joined first."""
    out = []
    for page in pages:
        flat = re.sub(r"-\n(?=[a-z])", "", page.text).replace("\n", " ")
        for s in SENTENCE_END.split(flat):
            words = s.split()
            # Tables and lists have no full stops; cut such runs so one never fills several chunks.
            out += [(" ".join(words[i:i + TARGET_WORDS]), page.number) for i in range(0, len(words), TARGET_WORDS)]
    return out


def chunk(pages: list[Page]) -> list[Chunk]:
    out: list[Chunk] = []
    current: list[tuple[str, int]] = []
    words = 0
    for sentence, page in sentences(pages):
        current.append((sentence, page))
        words += len(sentence.split())
        if words >= TARGET_WORDS:
            out.append(Chunk(" ".join(s for s, _ in current), current[0][1], current[-1][1]))
            current = current[-OVERLAP_SENTENCES:]
            words = sum(len(s.split()) for s, _ in current)
    if current and (not out or len(current) > OVERLAP_SENTENCES):
        out.append(Chunk(" ".join(s for s, _ in current), current[0][1], current[-1][1]))
    return out
