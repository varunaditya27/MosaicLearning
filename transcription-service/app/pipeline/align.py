"""Attach diarization speaker clusters to ASR segments.

1. Each word takes the turn it overlaps most (the nearest turn if none).
2. Words are grouped into sentences: a sentence ends at . ? ! (or the Devanagari danda), or at a pause.
3. Speaker changes are snapped to sentence boundaries, because pyannote turn edges are less precise
   than Whisper's sentence edges and tend to start a new speaker late (the previous speaker's turn
   runs on into the new sentence):
   - a short sentence goes whole to the speaker who finishes it (its last substantial run);
   - a long sentence (an unpunctuated stretch) keeps real changes, but runs too short to be a turn
     (fewer than `min_run_words` words and under `min_run_ms`) are merged into a neighbour.
4. Output segments are the ASR segments, split wherever the speaker changes inside one.

Segments without word timestamps take the cluster with the most overlap, as a whole.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.engines.base import RawSegment, Word

SENTENCE_END = (".", "?", "!", "।", "॥")


@dataclass
class Turn:
    start_ms: int
    end_ms: int
    cluster: str


@dataclass
class AlignedSegment:
    text: str
    start_ms: int
    end_ms: int
    confidence: float
    cluster: str | None


@dataclass
class AlignOptions:
    min_run_words: int = 3
    min_run_ms: int = 1000
    pause_ms: int = 700
    max_sentence_words: int = 30


def _overlap(a0: int, a1: int, b0: int, b1: int) -> int:
    return max(0, min(a1, b1) - max(a0, b0))


def cluster_for(start_ms: int, end_ms: int, turns: list[Turn]) -> str | None:
    if not turns:
        return None
    totals: dict[str, int] = {}
    for t in turns:
        ov = _overlap(start_ms, end_ms, t.start_ms, t.end_ms)
        if ov:
            totals[t.cluster] = totals.get(t.cluster, 0) + ov
    if totals:
        return max(totals.items(), key=lambda kv: kv[1])[0]
    mid = (start_ms + end_ms) / 2
    nearest = min(turns, key=lambda t: 0 if t.start_ms <= mid <= t.end_ms else min(abs(mid - t.start_ms), abs(mid - t.end_ms)))
    return nearest.cluster


# --- helpers over a list of (word, label) --------------------------------------------------------
def _runs(labels: list[str | None]) -> list[tuple[int, int]]:
    """[start, end) index ranges of equal consecutive labels."""
    runs, start = [], 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            runs.append((start, i))
            start = i
    return runs


def _substantial(words: list[Word], a: int, b: int, o: AlignOptions) -> bool:
    return (b - a) >= o.min_run_words or (words[b - 1].end_ms - words[a].start_ms) >= o.min_run_ms


def _duration(words: list[Word], a: int, b: int) -> int:
    return words[b - 1].end_ms - words[a].start_ms


def _label_short_sentence(words: list[Word], labels: list[str | None], o: AlignOptions, before: str | None) -> None:
    """A short sentence normally has one speaker: give it to the one who finishes it (pyannote tends to
    start a new speaker late, so the previous speaker's turn runs on into the sentence).

    That only holds for a run carried over from the previous sentence's speaker (`before`). A run of at
    least `min_run_words` words by someone else is a real speaker that Whisper merged into the same
    sentence (e.g. a student's answer and the teacher's "yes" with no punctuation between them), so
    the sentence is then smoothed like a long one instead of handed to one speaker.
    """
    runs = _runs(labels)
    if len(runs) < 2:
        return
    substantial = [r for r in runs if _substantial(words, *r, o)]
    chosen = substantial[-1] if substantial else max(runs, key=lambda r: _duration(words, *r))
    finisher = labels[chosen[0]]
    for i, (a, b) in enumerate(runs):
        carried = i == 0 and before is not None and labels[a] == before
        if labels[a] != finisher and not carried and (b - a) >= o.min_run_words:
            _smooth_long_sentence(words, labels, o)
            return
    labels[:] = [finisher] * len(labels)


def _smooth_long_sentence(words: list[Word], labels: list[str | None], o: AlignOptions) -> None:
    for _ in range(len(labels)):  # Bounded; each pass removes at least one short run or stops.
        runs = _runs(labels)
        short = [i for i, r in enumerate(runs) if not _substantial(words, *r, o)]
        if not short or len(runs) < 2:
            return
        i = short[0]
        a, b = runs[i]
        prev = runs[i - 1] if i > 0 else None
        nxt = runs[i + 1] if i + 1 < len(runs) else None
        if prev and nxt:
            target = prev if _duration(words, *prev) >= _duration(words, *nxt) else nxt
        else:
            target = prev or nxt
        for k in range(a, b):
            labels[k] = labels[target[0]]


def _sentences(words: list[Word], o: AlignOptions) -> list[tuple[int, int]]:
    out, start = [], 0
    for i, w in enumerate(words):
        last = i == len(words) - 1
        ends = w.text.strip().endswith(SENTENCE_END)
        pause = not last and words[i + 1].start_ms - w.end_ms >= o.pause_ms
        if last or ends or pause:
            out.append((start, i + 1))
            start = i + 1
    return out


# --- main ----------------------------------------------------------------------------------------
def align(segments: list[RawSegment], turns: list[Turn] | None, options: AlignOptions | None = None) -> list[AlignedSegment]:
    o = options or AlignOptions()
    if turns is None:
        return [AlignedSegment(s.text.strip(), s.start_ms, s.end_ms, s.confidence, None) for s in segments]

    # Flatten the words of all segments that have them, remembering their segment.
    words: list[Word] = []
    owner: list[int] = []
    for idx, seg in enumerate(segments):
        for w in seg.words or []:
            words.append(w)
            owner.append(idx)
    labels = [cluster_for(w.start_ms, w.end_ms, turns) for w in words]

    for a, b in _sentences(words, o):
        sub_words, sub_labels = words[a:b], labels[a:b]
        if len(sub_words) <= o.max_sentence_words:
            _label_short_sentence(sub_words, sub_labels, o, labels[a - 1] if a else None)
        else:
            _smooth_long_sentence(sub_words, sub_labels, o)
        labels[a:b] = sub_labels

    by_segment: dict[int, list[tuple[Word, str | None]]] = {}
    for w, lab, idx in zip(words, labels, owner):
        by_segment.setdefault(idx, []).append((w, lab))

    out: list[AlignedSegment] = []
    for idx, seg in enumerate(segments):
        if idx not in by_segment:
            out.append(AlignedSegment(seg.text.strip(), seg.start_ms, seg.end_ms, seg.confidence, cluster_for(seg.start_ms, seg.end_ms, turns)))
            continue
        items = by_segment[idx]
        for a, b in _runs([lab for _, lab in items]):
            group = [w for w, _ in items[a:b]]
            text = " ".join(w.text.strip() for w in group if w.text.strip())
            if text:
                out.append(AlignedSegment(text, group[0].start_ms, group[-1].end_ms, seg.confidence, items[a][1]))
    return out
