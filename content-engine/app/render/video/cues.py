"""When each part of a scene is spoken, so the picture can reveal it on its word.

`part_labels` lists a scene's parts in the order scenes/entry.py reveals them; `plan_cues` turns those labels and the
narration's word times into one start time per part.
"""
from __future__ import annotations

import re

from app.generate.models import SceneBase
from app.render.video.derive import SHELL_NAMES, derive

_STOPWORDS = {"a", "an", "the", "of", "and", "or", "to", "in", "on", "at", "is", "are", "by", "for", "with", "from", "as"}
_FIRST_CUE, _LAST_GAP = 0.9, 1.3  # seconds: nothing is revealed before the title has drawn or after the fade starts


def part_labels(scene: SceneBase) -> list[str]:
    """The text that names each revealable part of `scene`, in reveal order. Must match draw_<kind> in scenes/entry.py."""
    s = scene.model_dump()
    kind = s["kind"]
    if kind == "bullets":
        return s["items"]
    if kind == "flow":
        return s["steps"]
    if kind == "equation":
        return s["captions"]
    if kind == "compare":
        return [s["left_title"], *s["left_items"], s["right_title"], *s["right_items"]]
    if kind == "steps":
        return s["notes"] if s["notes"] else s["lines"]
    if kind == "fractions":
        return s["fractions"]
    if kind == "numberline":
        return s["labels"] if s["labels"] else [f"{p:g}" for p in s["points"]]
    if kind == "chart":
        return s["labels"]
    if kind == "shape":
        names = {"circle": 1, "rectangle": 2}.get(s["shape"], 3)
        return [*s["labels"][:names], *([s["caption"]] if s["caption"] else [])]
    if kind == "forces":
        return [f["label"] for f in s["forces"]]
    if kind == "cycle":
        return s["stages"]
    if kind == "diagram":
        return s["parts"]
    if kind == "timeline":
        return s["events"]
    if kind == "reaction":
        return [x["name"] for x in (*s["reactants"], *s["products"])]
    if kind == "atom":
        return ["nucleus", *SHELL_NAMES[: len(derive(scene)["shells"])]]
    if kind == "molecule":
        return derive(scene)["names"]
    if kind == "cell":
        return [x.replace("_", " ") for x in s["labels"]]
    if kind == "punnett":
        return [*derive(scene)["offspring"], *([s["caption"]] if s["caption"] else [])]
    if kind == "circuit":
        return s["labels"]
    if kind == "wave":
        return s["marks"]
    if kind == "graph":
        return [f"{pt['x']:g} {pt['y']:g}" for pt in derive(scene)["points"]]
    if kind == "rays":
        return s["marks"]
    if kind == "solid":
        return [*s["labels"], *([s["caption"]] if s["caption"] else [])]
    if kind == "probability":
        return [o["name"] for o in s["stage1"]] + ([" ".join(p["names"]) for p in derive(scene)["paths"]] if s["stage2"] else [])
    if kind == "table":
        return [row[0] for row in s["rows"]]
    if kind == "particles":
        return s["states"]
    if kind == "pyramid":
        return s["levels"]
    raise ValueError(f"unknown scene kind {kind}")


def _stem(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def _tokens(text: str) -> list[str]:
    found = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem(t) for t in found if t not in _STOPWORDS and (len(t) > 1 or t.isdigit())]


def _same(a: str, b: str) -> bool:
    """Equal words, or irregular plurals such as atrium and atria (a long shared start)."""
    if a == b:
        return True
    shared = len(next((x for x in range(min(len(a), len(b)), -1, -1) if a[:x] == b[:x]), 0) * "x")
    return shared >= max(4, min(len(a), len(b)) - 2)


def spread_words(text: str, seconds: float) -> list[float]:
    """Estimated start times for the words of `text` spoken over `seconds`, longer words taking longer."""
    lengths = [len(w) + 1 for w in text.split()]
    total = sum(lengths)
    if not total:
        return []
    starts, spent = [], 0
    for n in lengths:
        starts.append(seconds * spent / total)
        spent += n
    return starts


def word_times(text: str, starts: list[float]) -> list[float]:
    """A start time for every whitespace-separated word of `text`.

    The voice may speak a different number of words than the text has (numbers, symbols); then the times are
    spread over the words in proportion.
    """
    n, m = len(text.split()), len(starts)
    if not m or not n:
        return []
    if n == m:
        return list(starts)
    return [starts[min(m - 1, round(i * (m - 1) / max(1, n - 1)))] for i in range(n)]


def match_times(labels: list[str], text: str, times: list[float]) -> list[float | None]:
    """The moment each label is spoken, or None.

    A label whose words are spoken together gets that moment, and a narration word is used for one label only.
    Otherwise its head word (the one shared with the fewest other labels, the last on a tie) is looked for alone: a
    narrator who says "the atria" once reveals Right Atrium and Left Atrium together.
    """
    words = [_tokens(w) for w in text.split()]
    wanted = [_tokens(label) for label in labels]
    usable = len(times) == len(words)
    spoken = lambda token, j: any(_same(token, w) for w in words[j])  # noqa: E731
    taken: set[int] = set()
    found: list[float | None] = [None] * len(labels)
    for k, want in enumerate(wanted):
        if not (want and usable):
            continue
        best, best_score = None, 0.0
        span = 8 if all(t.isdigit() for t in want) else len(want) + 1  # numbers are spoken with words between them
        for i in range(len(words)):
            window = range(i, min(len(words), i + span))
            hit = [j for j in window if any(spoken(t, j) for t in want)]
            if not hit:
                continue
            score = sum(any(spoken(t, j) for j in window) for t in want) / len(want)
            if score > best_score and hit[0] not in taken:
                best, best_score = hit[0], score
        if best is not None and best_score >= 0.6:
            taken.add(best)
            found[k] = times[best]
    shared: dict[int, int] = {}
    for k, want in enumerate(wanted):
        if found[k] is not None or not (want and usable):
            continue
        head = min(reversed(want), key=lambda t: sum(any(_same(t, o) for o in other) for other in wanted))
        at = next((j for j in range(len(words)) if spoken(head, j)), None)
        if at is not None:
            found[k] = times[at] + 0.35 * shared.get(at, 0)  # labels sharing one word appear one after another
            shared[at] = shared.get(at, 0) + 1
    return found


def fill_gaps(known: list[float | None], hold: float) -> list[float]:
    """Give every part a time: unmatched ones are spread evenly between their matched neighbours."""
    last = max(_FIRST_CUE, hold - _LAST_GAP)
    n = len(known)
    anchors = [(-1, _FIRST_CUE - 0.5)] + [(i, t) for i, t in enumerate(known) if t is not None] + [(n, last + 0.5)]
    out: list[float] = []
    for i in range(n):
        if known[i] is not None:
            out.append(min(max(known[i], _FIRST_CUE), last))
            continue
        (i0, t0), (i1, t1) = next((a, b) for a, b in zip(anchors, anchors[1:]) if a[0] < i < b[0])
        out.append(min(max(t0 + (t1 - t0) * (i - i0) / (i1 - i0), _FIRST_CUE), last))
    return out


def plan_cues(scene: SceneBase, starts: list[float], hold: float) -> list[float]:
    """Reveal time in seconds for each of the scene's parts. `starts` are the spoken words' start times (may be empty)."""
    labels = part_labels(scene)
    times = word_times(scene.narration, starts)
    return fill_gaps(match_times(labels, scene.narration, times), hold)
