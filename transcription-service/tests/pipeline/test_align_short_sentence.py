"""The short-sentence rule in app/pipeline/align.py (synthetic words and turns only).

A short sentence goes whole to the speaker who finishes it, because pyannote tends to start a new
speaker late. The exception: a run of at least `min_run_words` words by a speaker who did not end the
previous sentence is a real speaker (Whisper merged two speakers into one sentence), so it keeps its
words.
"""

from __future__ import annotations

import pytest

from app.engines.base import RawSegment, Word
from app.pipeline.align import AlignOptions, Turn, align


def words(spec: str, start: int = 0, step: int = 300) -> list[Word]:
    """'a b c.' -> Words `step` ms each, back to back (no pauses), from `start`."""
    return [Word(" " + t, start + i * step, start + (i + 1) * step) for i, t in enumerate(spec.split())]


def labelled(out):
    return [(s.text, s.cluster) for s in out]


# Every case: the teacher (T) asks "teacher asks now." (0-900 ms), then a six-word sentence follows
# (900-2700 ms, 300 ms a word), so three words are 900 ms: substantial by word count, not by time.
QUESTION = words("teacher asks now.", 0)
ANSWER = words("yes we know the answer now.", 900)


def run(turns, options=None, first=QUESTION, second=ANSWER):
    segs = [RawSegment("a", first[0].start_ms, first[-1].end_ms, 0.9, first)] if first else []
    segs.append(RawSegment("b", second[0].start_ms, second[-1].end_ms, 0.9, second))
    return labelled(align(segs, turns, options))


def test_fresh_speaker_with_enough_words_keeps_them():
    out = run([Turn(0, 900, "T"), Turn(900, 1800, "S"), Turn(1800, 2700, "T")])
    assert out == [("teacher asks now.", "T"), ("yes we know", "S"), ("the answer now.", "T")]


def test_fresh_speaker_below_min_run_words_goes_to_finisher():
    # Two words (600 ms) are neither enough words nor enough time: treated as a late start.
    out = run([Turn(0, 900, "T"), Turn(900, 1500, "S"), Turn(1500, 2700, "T")])
    assert out == [("teacher asks now.", "T"), ("yes we know the answer now.", "T")]


def test_carried_over_speaker_goes_to_finisher_even_with_many_words():
    # T asked the question and pyannote kept T on for three words of S's sentence: late onset.
    out = run([Turn(0, 1800, "T"), Turn(1800, 2700, "S")])
    assert out == [("teacher asks now.", "T"), ("yes we know the answer now.", "S")]


def test_third_speaker_starting_the_sentence_is_fresh():
    out = run([Turn(0, 900, "T"), Turn(900, 1800, "X"), Turn(1800, 2700, "S")])
    assert out == [("teacher asks now.", "T"), ("yes we know", "X"), ("the answer now.", "S")]


def test_first_sentence_of_the_recording_has_no_carry_over():
    # Nothing came before, so a leading run cannot be a late start: both speakers keep their words.
    out = run([Turn(900, 1800, "S"), Turn(1800, 2700, "T")], first=None)
    assert out == [("yes we know", "S"), ("the answer now.", "T")]


@pytest.mark.parametrize("min_run_words, expected", [
    (3, [("teacher asks now.", "T"), ("yes we know", "S"), ("the answer now.", "T")]),
    (4, [("teacher asks now.", "T"), ("yes we know the answer now.", "T")]),
])
def test_min_run_words_sets_how_long_a_fresh_run_must_be(min_run_words, expected):
    # min_run_ms=800 makes T's three closing words (900 ms) clearly the finisher at either setting.
    o = AlignOptions(min_run_words=min_run_words, min_run_ms=800)
    assert run([Turn(0, 900, "T"), Turn(900, 1800, "S"), Turn(1800, 2700, "T")], o) == expected


def test_one_word_flicker_inside_the_finishers_part_merges():
    # S answers (4 words); T closes with "right so now.", where "so" is a 200 ms S flicker. T's two
    # words are 1 s each (substantial), so the flicker joins T and the real change stays.
    second = words("yes we know it", 900) + [Word(" right", 2100, 3100), Word(" so", 3100, 3300), Word(" now.", 3300, 4300)]
    turns = [Turn(0, 900, "T"), Turn(900, 2100, "S"), Turn(2100, 3100, "T"), Turn(3100, 3300, "S"), Turn(3300, 4300, "T")]
    out = run(turns, second=second)
    assert out == [("teacher asks now.", "T"), ("yes we know it", "S"), ("right so now.", "T")]


def test_known_limit_flicker_that_fragments_both_parts_loses_the_split():
    # Known limit, not a goal: run lengths are measured before flickers are merged. When a flicker
    # cuts T's three closing words into one-word runs, no T run counts, so S gets the whole sentence.
    turns = [Turn(0, 900, "T"), Turn(900, 1800, "S"), Turn(1800, 2100, "T"), Turn(2100, 2400, "S"), Turn(2400, 2700, "T")]
    assert run(turns) == [("teacher asks now.", "T"), ("yes we know the answer now.", "S")]


def test_single_speaker_sentence_is_untouched():
    out = run([Turn(0, 900, "T"), Turn(900, 2700, "S")])
    assert out == [("teacher asks now.", "T"), ("yes we know the answer now.", "S")]


def test_long_sentences_are_not_affected():
    # Above max_sentence_words the long-stretch smoothing applies as before.
    o = AlignOptions(max_sentence_words=5)
    out = run([Turn(0, 900, "T"), Turn(900, 1500, "S"), Turn(1500, 2700, "T")], o)
    # The 2-word S run is a flicker inside a long stretch: merged into T.
    assert out == [("teacher asks now.", "T"), ("yes we know the answer now.", "T")]
