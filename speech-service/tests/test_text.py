import numpy as np
import pytest

from app.errors import AppError
from app.text import MAX_CHUNK, PAUSE_SECONDS, TARGET_RMS, chunks, join, level


def test_text_is_split_into_sentences_in_every_script():
    assert chunks("One. Two! Three?") == ["One.", "Two!", "Three?"]
    assert chunks("पहला वाक्य। दूसरा वाक्य।") == ["पहला वाक्य।", "दूसरा वाक्य।"]


def test_blank_space_is_collapsed_and_empty_text_gives_nothing():
    assert chunks("  a   b \n c. ") == ["a b c."]
    assert chunks("   ") == []


def test_a_long_sentence_is_cut_at_a_comma_and_every_piece_fits():
    sentence = ", ".join(["word " * 8] * 12)
    pieces = chunks(sentence)
    assert len(pieces) > 1 and all(len(p) <= MAX_CHUNK for p in pieces)
    assert " ".join(pieces).replace(" ,", ",").count("word") == 96  # nothing lost


def test_a_long_run_without_spaces_is_still_cut():
    assert all(len(p) <= MAX_CHUNK for p in chunks("x" * 1000))


def test_level_brings_quiet_and_loud_speech_to_the_same_loudness():
    t = np.sin(np.linspace(0, 200, 24000)).astype(np.float32)
    for amplitude in (0.01, 0.2):
        out = level(t * amplitude)
        assert abs(float(np.sqrt(np.mean(out ** 2))) - TARGET_RMS) < 0.005


def test_level_never_clips():
    spiky = np.zeros(24000, dtype=np.float32)
    spiky[100] = 1.0
    spiky[:50] = 0.05
    assert float(np.abs(level(spiky)).max()) <= 0.95 + 1e-6


def test_silence_is_an_error_to_retry():
    with pytest.raises(AppError) as e:
        level(np.zeros(100, dtype=np.float32))
    assert e.value.status == 502 and e.value.retryable


def test_join_puts_one_pause_between_pieces_and_none_at_the_ends():
    one = np.ones(100, dtype=np.float32)
    out = join([one, one, one], 1000)
    assert len(out) == 300 + 2 * int(PAUSE_SECONDS * 1000)
    assert out[0] == 1 and out[-1] == 1
