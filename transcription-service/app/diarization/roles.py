"""Map anonymous diarization clusters to the contract's roles: teacher, student, background.

This is a heuristic hint, not ground truth (transcript.json says so). Each cluster gets a weighted score
from four features; the highest score is the teacher. With the default weights (share only) this is the
documented rule "most speaking time = teacher". Other weights are tuned from measured benchmark data.
No cluster is ever linked to a real person.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

import numpy as np

from app.config import Settings
from app.pipeline.align import AlignedSegment, Turn
from app.pipeline.preprocess import rms


@dataclass
class ClusterStats:
    cluster: str
    share: float  # Fraction of all diarized speech time.
    median_turn_ms: float
    rel_loudness: float  # RMS relative to the loudest cluster, 0..1.
    mean_confidence: float


def cluster_stats(turns: list[Turn], segments: list[AlignedSegment], samples: np.ndarray | None) -> list[ClusterStats]:
    by_cluster: dict[str, list[Turn]] = {}
    for t in turns:
        by_cluster.setdefault(t.cluster, []).append(t)
    total = sum(t.end_ms - t.start_ms for t in turns) or 1

    loud: dict[str, float] = {}
    for c, ts in by_cluster.items():
        if samples is None:
            loud[c] = 0.0
            continue
        # Duration-weighted RMS over the cluster's turns.
        weights = [t.end_ms - t.start_ms for t in ts]
        values = [rms(samples, t.start_ms, t.end_ms) for t in ts]
        loud[c] = float(np.average(values, weights=weights)) if sum(weights) else 0.0
    max_loud = max(loud.values(), default=0.0) or 1.0

    stats = []
    for c, ts in by_cluster.items():
        confs = [s.confidence for s in segments if s.cluster == c]
        stats.append(
            ClusterStats(
                cluster=c,
                share=sum(t.end_ms - t.start_ms for t in ts) / total,
                median_turn_ms=statistics.median(t.end_ms - t.start_ms for t in ts),
                rel_loudness=loud[c] / max_loud,
                mean_confidence=statistics.fmean(confs) if confs else 0.0,
            )
        )
    return stats


def assign_roles(stats: list[ClusterStats], s: Settings) -> dict[str, str]:
    if not stats:
        return {}
    max_turn = max(st.median_turn_ms for st in stats) or 1.0

    def score(st: ClusterStats) -> float:
        return (
            s.role_weight_share * st.share
            + s.role_weight_turn_length * (st.median_turn_ms / max_turn)
            + s.role_weight_loudness * st.rel_loudness
            + s.role_weight_confidence * st.mean_confidence
        )

    # Ties break on speaking time, then cluster name, so the result is deterministic.
    teacher = max(stats, key=lambda st: (score(st), st.share, st.cluster)).cluster
    roles: dict[str, str] = {}
    for st in stats:
        if st.cluster == teacher:
            roles[st.cluster] = "teacher"
        elif st.share < s.background_max_share and (
            st.rel_loudness < s.background_max_rel_loudness or st.mean_confidence < s.background_max_confidence
        ):
            roles[st.cluster] = "background"
        else:
            roles[st.cluster] = "student"
    return roles
