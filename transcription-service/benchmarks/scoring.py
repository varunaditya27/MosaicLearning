"""Scoring for the ASR benchmark: word error rate and teacher/student label accuracy.

Pure functions, no models, so they are unit-tested in tests/benchmarks/.
"""

from __future__ import annotations

import csv
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import jiwer

ROLES = ("teacher", "student", "background")
FRAME_MS = 100


# --- WER -----------------------------------------------------------------------------------------
def normalize(text: str) -> str:
    """Case-fold, drop punctuation, collapse spaces. Keeps every script's letters and combining marks,
    so it works for Devanagari, Kannada, Telugu and Tamil as well as English.
    Limits: "4" and "four" still count as different words."""
    text = unicodedata.normalize("NFC", text).casefold()
    text = "".join(" " if unicodedata.category(ch).startswith("P") else ch for ch in text)
    return " ".join(text.split())


@dataclass
class WerResult:
    wer: float
    substitutions: int
    deletions: int
    insertions: int
    reference_words: int


def word_error_rate(reference: str, hypothesis: str) -> WerResult:
    ref, hyp = normalize(reference), normalize(hypothesis)
    if not ref:
        raise ValueError("reference transcript is empty")
    if not hyp:
        n = len(ref.split())
        return WerResult(1.0, 0, n, 0, n)
    o = jiwer.process_words(ref, hyp)
    return WerResult(o.wer, o.substitutions, o.deletions, o.insertions, o.substitutions + o.deletions + o.hits)


# --- speaker roles -------------------------------------------------------------------------------
@dataclass
class Span:
    start_ms: int
    end_ms: int
    role: str


def parse_time(value: str) -> int:
    """'83.5', '1:23.5' or '0:01:23.5' -> milliseconds."""
    seconds = 0.0
    for part in value.strip().split(":"):
        seconds = seconds * 60 + float(part)
    return int(round(seconds * 1000))


def read_speakers(path: Path) -> list[Span]:
    """CSV with a header row: start,end,role (role is teacher, student or background)."""
    spans = []
    with path.open(newline="") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            role = row["role"].strip().lower()
            if role not in ROLES:
                raise ValueError(f"{path.name} line {i}: role must be one of {ROLES}, got {role!r}")
            start, end = parse_time(row["start"]), parse_time(row["end"])
            if end <= start:
                raise ValueError(f"{path.name} line {i}: end must be after start")
            spans.append(Span(start, end, role))
    return spans


@dataclass
class RoleResult:
    accuracy: float | None  # Share of reference speech the service labelled with the right role.
    coverage: float  # Share of reference speech that has any labelled segment at all.
    reference_seconds: float
    # Per reference role: share of its labelled time that got the right role. Overall accuracy alone
    # hides a service that calls everyone "teacher" (the teacher usually talks most).
    per_role_accuracy: dict[str, float | None] = field(default_factory=dict)
    confusion_seconds: dict[str, dict[str, float]] = field(default_factory=dict)  # reference -> hypothesis


def _frames(spans: list[Span]) -> dict[int, str]:
    out: dict[int, str] = {}
    for s in spans:
        for f in range(s.start_ms // FRAME_MS, (s.end_ms + FRAME_MS - 1) // FRAME_MS):
            out[f] = s.role
    return out


def role_scores(reference: list[Span], segments: list[dict]) -> RoleResult:
    """Compare in 100 ms frames. Segments without a `speaker` (detection off) count as uncovered."""
    ref = _frames(reference)
    hyp = _frames([Span(s["start_time_ms"], s["end_time_ms"], s["speaker"]) for s in segments if s.get("speaker")])
    confusion: dict[str, dict[str, float]] = {}
    covered = correct = 0
    for f, r in ref.items():
        h = hyp.get(f, "none")
        row = confusion.setdefault(r, {})
        row[h] = row.get(h, 0.0) + FRAME_MS / 1000
        if h != "none":
            covered += 1
            correct += h == r
    total = len(ref)
    per_role: dict[str, float | None] = {}
    for r, row in confusion.items():
        labelled = sum(v for h, v in row.items() if h != "none")
        per_role[r] = row.get(r, 0.0) / labelled if labelled else None
    return RoleResult(
        accuracy=correct / covered if covered else None,
        coverage=covered / total if total else 0.0,
        reference_seconds=total * FRAME_MS / 1000,
        per_role_accuracy=per_role,
        confusion_seconds={r: {h: round(v, 1) for h, v in row.items()} for r, row in confusion.items()},
    )
