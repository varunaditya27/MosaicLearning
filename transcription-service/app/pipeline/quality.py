"""Overall confidence, the quality flag (contract thresholds) and noisy segments."""

from __future__ import annotations

from app.config import Settings


def overall_confidence(segments: list[dict]) -> float:
    """Duration-weighted mean of segment confidence; 0 for an empty transcript."""
    total = sum(max(1, s["end_time_ms"] - s["start_time_ms"]) for s in segments)
    if not total:
        return 0.0
    value = sum(s["confidence"] * max(1, s["end_time_ms"] - s["start_time_ms"]) for s in segments) / total
    return round(min(1.0, max(0.0, value)), 4)


def quality_flag(confidence: float) -> str:
    # transcript.json: good > 0.85, fair 0.70 to 0.85, poor < 0.70.
    if confidence > 0.85:
        return "good"
    if confidence >= 0.70:
        return "fair"
    return "poor"


def noisy_segments(segments: list[dict], s: Settings) -> list[dict]:
    out = []
    for seg in segments:
        c = seg["confidence"]
        if c < s.noisy_high_below:
            sev = "high"
        elif c < s.noisy_medium_below:
            sev = "medium"
        elif c < s.noisy_low_below:
            sev = "low"
        else:
            continue
        out.append({"segment_id": seg["id"], "severity": sev})
    return out
