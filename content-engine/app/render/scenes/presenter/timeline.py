"""What the presenter does at each moment of a scene. Pure arithmetic with no drawing, so it works for any character.

Inputs are the narration's word start times (from the speech model), how long the speech lasts, and the times each part
of the picture is revealed. Output is a `Moment`: a mouth shape and a few numbers between 0 and 1 that a character turns
into movement in its own way.
"""
from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass

OPEN_MOUTHS = ("small", "wide", "round", "teeth", "oo")
WORD_MOUTH_SECONDS = 0.32  # a mouth stays open at most this long for one word
BLINK_EVERY, BLINK_FOR, FIRST_BLINK = 3.4, 0.12, 1.6
NOD_SECONDS = 0.35
REACH_RISE, REACH_HOLD, REACH_FALL = 0.25, 0.9, 0.45


@dataclass(frozen=True)
class Moment:
    mouth: str  # one of poses.MOUTH: closed, smile, small, wide, round, teeth, oo
    blink: float  # 1 while the eyes are shut
    nod: float  # 0..1, how far the head dips
    reach: float  # 0..1, how far she points toward the picture
    sway: float  # -1..1, slow breathing


def _bump(since: float, length: float) -> float:
    return math.sin(math.pi * since / length) if 0 <= since < length else 0.0


def _reach(since: float) -> float:
    if since < 0:
        return 0.0
    if since < REACH_RISE:
        return math.sin(0.5 * math.pi * since / REACH_RISE)
    if since < REACH_RISE + REACH_HOLD:
        return 1.0
    fall = since - REACH_RISE - REACH_HOLD
    return math.cos(0.5 * math.pi * fall / REACH_FALL) if fall < REACH_FALL else 0.0


class Timeline:
    def __init__(self, words: list[float], speech_seconds: float, cues: list[float]) -> None:
        self.words = sorted(words)
        self.speech_seconds = speech_seconds
        self.cues = sorted(cues)

    def mouth(self, t: float) -> str:
        if not self.words or t < self.words[0] or t >= self.speech_seconds:
            return "smile"
        i = bisect_right(self.words, t) - 1
        following = self.words[i + 1] if i + 1 < len(self.words) else self.speech_seconds
        end = min(following, self.words[i] + WORD_MOUTH_SECONDS)
        return OPEN_MOUTHS[i % len(OPEN_MOUTHS)] if t < end else "closed"

    def at(self, t: float) -> Moment:
        blink = 1.0 if t >= FIRST_BLINK and (t - FIRST_BLINK) % BLINK_EVERY < BLINK_FOR else 0.0
        return Moment(
            mouth=self.mouth(t),
            blink=blink,
            nod=max((_bump(t - c, NOD_SECONDS) for c in self.cues), default=0.0),
            reach=max((_reach(t - c) for c in self.cues), default=0.0),
            sway=math.sin(2 * math.pi * t / 4.2),
        )
