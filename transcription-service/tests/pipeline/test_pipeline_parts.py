"""Align, role labelling, quality and preprocessing, on synthetic data."""

from __future__ import annotations

import numpy as np
import pytest

from app.config import Settings
from app.diarization.roles import ClusterStats, assign_roles, cluster_stats
from app.engines.base import RawSegment, Word
from app.errors import TranscriptionFailed
from app.pipeline.align import AlignedSegment, AlignOptions, Turn, align
from app.pipeline.preprocess import to_wav
from app.pipeline.quality import noisy_segments, overall_confidence, quality_flag
from tests.conftest import write_tone

T = [Turn(0, 5000, "A"), Turn(5000, 7000, "B"), Turn(9000, 10000, "A")]


# --- align ---------------------------------------------------------------------------------------
def words(spec: str, start: int = 0, step: int = 300) -> list[Word]:
    """'a b c.' -> Words 300 ms each, back to back (no pauses), from `start`."""
    return [Word(" " + t, start + i * step, start + (i + 1) * step) for i, t in enumerate(spec.split())]


def labelled(out):
    return [(s.text, s.cluster) for s in out]


def test_align_splits_at_sentence_boundary_on_speaker_change():
    ws = words("Plants make food. Why are leaves green?")  # 0-900 A, 900-2100 B
    out = align([RawSegment("x", 0, 2100, 0.8, ws)], [Turn(0, 900, "A"), Turn(900, 2100, "B")])
    assert labelled(out) == [("Plants make food.", "A"), ("Why are leaves green?", "B")]
    assert all(s.confidence == 0.8 for s in out)


def test_flicker_word_at_sentence_start_joins_its_sentence():
    # A 300 ms diarization flicker over the first word ("How" in the test clip).
    ws = words("How many of you have answers?")
    out = align([RawSegment("x", 0, 1800, 0.9, ws)], [Turn(0, 300, "S"), Turn(300, 1800, "T")])
    assert labelled(out) == [("How many of you have answers?", "T")]


def test_late_diarization_onset_gives_sentence_to_finishing_speaker():
    # The previous speaker's turn runs on into a new sentence; the new speaker finishes it.
    prev = words("they are cheating us.", 0)  # 0-1200 S
    question = words("Why do you think that the sellers or the producers cheat?", 1500)  # 1500-4800
    turns = [Turn(0, 3300, "S"), Turn(3300, 4800, "T")]  # S runs 6 words into the question
    out = align([RawSegment("a", 0, 1200, 0.9, prev), RawSegment("b", 1500, 4800, 0.9, question)], turns)
    assert labelled(out) == [("they are cheating us.", "S"), ("Why do you think that the sellers or the producers cheat?", "T")]


def test_trailing_fragment_after_sentence_end_joins_next_sentence():
    # "my" overlaps the previous speaker by a few ms but starts the next speaker's sentence.
    a = words("what did you do then?", 0)  # 0-1500 T
    b = words("my teacher told me to check the date.", 1500)  # 1500-3900
    out = align([RawSegment("a", 0, 1500, 0.9, a), RawSegment("b", 1500, 3900, 0.9, b)], [Turn(0, 1700, "T"), Turn(1700, 3900, "S")])
    assert labelled(out) == [("what did you do then?", "T"), ("my teacher told me to check the date.", "S")]


def test_fresh_speaker_inside_short_sentence_is_not_handed_to_finisher():
    # Whisper merged a student's answer and the teacher's reply into one sentence. The teacher's one
    # word is stretched past ALIGN_MIN_RUN_MS, so it counts as substantial and "finishes" the sentence,
    # but the student's run started fresh (the previous sentence was the teacher's), so it stays and
    # the sentence is smoothed instead: the student keeps their words, flickers join the teacher.
    q = words("what did you do then?", 0)  # 0-1500 T
    ans = words("you have to check the date", 1500)  # 1500-3300 S
    ans += [Word(" manufacture", 3300, 4500), Word(" date,", 4500, 4800), Word(" yes.", 4800, 5100)]
    turns = [Turn(0, 1500, "T"), Turn(1500, 3300, "S"), Turn(3300, 4500, "T"), Turn(4500, 4800, "S"), Turn(4800, 5100, "X")]
    out = align([RawSegment("a", 0, 1500, 0.9, q), RawSegment("b", 1500, 5100, 0.9, ans)], turns)
    assert labelled(out) == [
        ("what did you do then?", "T"),
        ("you have to check the date", "S"),
        ("manufacture date, yes.", "T"),
    ]


def test_long_unpunctuated_stretch_keeps_real_change_but_drops_flicker():
    o = AlignOptions(max_sentence_words=10)
    ws = words("one two three four five six seven eight nine ten eleven twelve thirteen fourteen")  # 14 words
    turns = [Turn(0, 1500, "A"), Turn(1500, 1800, "B"), Turn(1800, 2700, "A"), Turn(2700, 4200, "B")]
    out = align([RawSegment("x", 0, 4200, 0.9, ws)], turns, o)
    # Word 6 is a one-word flicker of B inside A; the change to B at word 10 is real.
    assert labelled(out) == [("one two three four five six seven eight nine", "A"), ("ten eleven twelve thirteen fourteen", "B")]


def test_pause_splits_sentences_without_punctuation():
    a = words("first speaker talks here", 0)  # 0-1200 A
    b = words("second one answers now", 2200)  # 1 s pause
    out = align([RawSegment("x", 0, 3400, 0.9, a + b)], [Turn(0, 1200, "A"), Turn(2200, 3400, "B")])
    assert labelled(out) == [("first speaker talks here", "A"), ("second one answers now", "B")]


def test_align_majority_without_words():
    out = align([RawSegment(" hello ", 4000, 7000, 0.7)], T)
    assert out[0].cluster == "B" and out[0].text == "hello"  # 2000 ms with B vs 1000 ms with A


def test_align_gap_uses_nearest_turn():
    assert align([RawSegment("gap", 7600, 8000, 0.7)], T)[0].cluster == "B"
    assert align([RawSegment("gap", 8500, 8900, 0.7)], T)[0].cluster == "A"


def test_align_without_diarization_has_no_cluster():
    assert align([RawSegment("x", 0, 10, 0.5)], None)[0].cluster is None


def test_align_empty_turns_has_no_cluster():
    assert align([RawSegment("x", 0, 10, 0.5)], [])[0].cluster is None


# --- roles ---------------------------------------------------------------------------------------
def stats(c, share, turn=1000.0, loud=1.0, conf=0.9):
    return ClusterStats(c, share, turn, loud, conf)


def test_default_roles_most_speaking_time_is_teacher():
    roles = assign_roles([stats("A", 0.3), stats("B", 0.6), stats("C", 0.1)], Settings())
    assert roles == {"A": "student", "B": "teacher", "C": "student"}  # background is off by default


def test_single_cluster_is_teacher():
    assert assign_roles([stats("A", 1.0)], Settings()) == {"A": "teacher"}


def test_loudness_weight_can_pick_quieter_talker_as_student():
    s = Settings(role_weight_share=1.0, role_weight_loudness=1.0)
    # Chatty but distant student (0.55 share, quiet) vs teacher near the mic (0.45 share, loud).
    roles = assign_roles([stats("S", 0.55, loud=0.3), stats("T", 0.45, loud=1.0)], s)
    assert roles == {"S": "student", "T": "teacher"}


def test_background_when_enabled():
    s = Settings(background_max_share=0.05, background_max_rel_loudness=0.2)
    roles = assign_roles([stats("T", 0.9), stats("S", 0.08), stats("N", 0.02, loud=0.1)], s)
    assert roles == {"T": "teacher", "S": "student", "N": "background"}


def test_cluster_stats_features():
    samples = np.concatenate([np.full(16000 * 5, 1000, np.int16), np.full(16000 * 5, 100, np.int16)])
    turns = [Turn(0, 5000, "A"), Turn(5000, 10000, "B")]
    segs = [AlignedSegment("a", 0, 5000, 0.9, "A"), AlignedSegment("b", 5000, 10000, 0.5, "B")]
    by = {s.cluster: s for s in cluster_stats(turns, segs, samples)}
    assert by["A"].share == pytest.approx(0.5) and by["A"].rel_loudness == pytest.approx(1.0)
    assert by["B"].rel_loudness == pytest.approx(0.1) and by["B"].mean_confidence == pytest.approx(0.5)


# --- quality -------------------------------------------------------------------------------------
@pytest.mark.parametrize("c, flag", [(0.86, "good"), (0.85, "fair"), (0.70, "fair"), (0.6999, "poor"), (0.0, "poor")])
def test_quality_flag_thresholds(c, flag):
    assert quality_flag(c) == flag


def test_overall_confidence_is_duration_weighted_and_empty_is_zero():
    segs = [
        {"id": 1, "start_time_ms": 0, "end_time_ms": 3000, "confidence": 1.0},
        {"id": 2, "start_time_ms": 3000, "end_time_ms": 4000, "confidence": 0.6},
    ]
    assert overall_confidence(segs) == pytest.approx(0.9)
    assert overall_confidence([]) == 0.0


def test_noisy_segment_severity():
    segs = [{"id": i, "confidence": c} for i, c in enumerate([0.9, 0.65, 0.5, 0.2], start=1)]
    assert noisy_segments(segs, Settings()) == [
        {"segment_id": 2, "severity": "low"},
        {"segment_id": 3, "severity": "medium"},
        {"segment_id": 4, "severity": "high"},
    ]


# --- preprocess ----------------------------------------------------------------------------------
def test_to_wav_decodes_and_measures(tmp_path):
    src = tmp_path / "in.wav"
    write_tone(src, seconds=2.0, rate=44_100)
    audio = to_wav(src, tmp_path / "out.wav", max_duration_s=60)
    assert audio.duration_s == pytest.approx(2.0, abs=0.01)
    assert audio.samples.dtype == np.int16


def test_to_wav_rejects_too_long(tmp_path):
    src = tmp_path / "in.wav"
    write_tone(src, seconds=3.0)
    with pytest.raises(TranscriptionFailed, match="longer than"):
        to_wav(src, tmp_path / "out.wav", max_duration_s=1)


def test_to_wav_rejects_garbage(tmp_path):
    src = tmp_path / "in.mp3"
    src.write_bytes(b"nope")
    with pytest.raises(TranscriptionFailed, match="could not be decoded"):
        to_wav(src, tmp_path / "out.wav", max_duration_s=60)
