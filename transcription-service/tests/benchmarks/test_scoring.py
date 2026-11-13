"""Scoring functions of the benchmark (synthetic text only)."""

from __future__ import annotations

import pytest

from benchmarks.scoring import Span, normalize, parse_time, read_speakers, role_scores, word_error_rate


def test_normalize_drops_punctuation_and_case_keeps_scripts():
    assert normalize("Plants make FOOD!  Why?") == "plants make food why"
    # Devanagari letters and vowel signs survive; the danda (punctuation) does not.
    assert normalize("पौधे भोजन बनाते हैं।") == "पौधे भोजन बनाते हैं"


def test_wer_counts():
    r = word_error_rate("the cat sat on the mat", "the cat sit on mat")
    assert (r.substitutions, r.deletions, r.insertions, r.reference_words) == (1, 1, 0, 6)
    assert r.wer == pytest.approx(2 / 6)
    r = word_error_rate("the cat sat", "the big cat sat")
    assert (r.substitutions, r.deletions, r.insertions, r.reference_words) == (0, 0, 1, 3)


def test_wer_ignores_punctuation_and_case():
    assert word_error_rate("Hello, kids.", "hello kids").wer == 0.0


def test_wer_empty_hypothesis_is_all_deletions():
    r = word_error_rate("one two three", "")
    assert r.wer == 1.0 and r.deletions == 3


def test_wer_empty_reference_is_an_error():
    with pytest.raises(ValueError):
        word_error_rate(" . ", "x")


@pytest.mark.parametrize("value, ms", [("83.5", 83500), ("1:23.5", 83500), ("0:01:23.5", 83500), ("2", 2000)])
def test_parse_time(value, ms):
    assert parse_time(value) == ms


def test_read_speakers(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("start,end,role\n0:00,0:10,Teacher\n10,12.5,student\n")
    assert read_speakers(p) == [Span(0, 10000, "teacher"), Span(10000, 12500, "student")]
    p.write_text("start,end,role\n0,1,principal\n")
    with pytest.raises(ValueError, match="role must be"):
        read_speakers(p)


def seg(a, b, speaker=None):
    s = {"start_time_ms": a, "end_time_ms": b}
    if speaker:
        s["speaker"] = speaker
    return s


def test_role_scores_accuracy_coverage_confusion():
    ref = [Span(0, 6000, "teacher"), Span(6000, 10000, "student")]
    hyp = [seg(0, 5000, "teacher"), seg(6000, 8000, "teacher"), seg(8000, 10000, "student")]
    r = role_scores(ref, hyp)
    # 10 s of reference; 1 s (5-6 s) not covered; of 9 s covered, 2 s are wrong.
    assert r.reference_seconds == 10.0
    assert r.coverage == pytest.approx(0.9)
    assert r.accuracy == pytest.approx(7 / 9)
    assert r.confusion_seconds == {"teacher": {"teacher": 5.0, "none": 1.0}, "student": {"teacher": 2.0, "student": 2.0}}
    assert r.per_role_accuracy == {"teacher": pytest.approx(1.0), "student": pytest.approx(0.5)}


def test_everyone_called_teacher_shows_zero_for_students():
    ref = [Span(0, 9000, "teacher"), Span(9000, 10000, "student")]
    r = role_scores(ref, [seg(0, 10000, "teacher")])
    assert r.accuracy == pytest.approx(0.9)  # looks good...
    assert r.per_role_accuracy["student"] == 0.0  # ...but every student second is wrong


def test_role_scores_without_speakers_has_no_accuracy():
    r = role_scores([Span(0, 1000, "teacher")], [seg(0, 1000)])
    assert r.accuracy is None and r.coverage == 0.0
