from app.render.scenes.presenter.timeline import OPEN_MOUTHS, Timeline

WORDS = [1.0, 1.2, 2.0]
LINE = Timeline(WORDS, speech_seconds=2.4, cues=[1.0])


def test_the_mouth_is_closed_in_a_smile_before_the_first_word_and_after_the_speech():
    assert LINE.mouth(0.5) == "smile" and LINE.mouth(2.4) == "smile" and LINE.mouth(9.0) == "smile"


def test_the_mouth_opens_on_a_word_and_closes_in_a_pause():
    assert LINE.mouth(1.05) == OPEN_MOUTHS[0]
    assert LINE.mouth(1.25) == OPEN_MOUTHS[1]
    assert LINE.mouth(1.6) == "closed"  # the word ended long ago and the next starts at 2.0
    assert LINE.mouth(2.05) == OPEN_MOUTHS[2]


def test_a_word_keeps_the_mouth_open_for_less_than_the_gap_to_the_next_word():
    assert LINE.mouth(1.15) == OPEN_MOUTHS[0]
    assert LINE.mouth(1.21) == OPEN_MOUTHS[1]


def test_she_nods_and_reaches_when_a_part_is_revealed_then_relaxes():
    assert LINE.at(0.9).nod == 0 and LINE.at(0.9).reach == 0
    assert LINE.at(1.17).nod > 0.99
    assert LINE.at(1.6).nod == 0
    assert LINE.at(1.6).reach == 1
    assert LINE.at(3.0).reach == 0


def test_with_no_cues_she_only_breathes_and_talks():
    quiet = Timeline([], 0.0, [])
    moment = quiet.at(1.0)
    assert (moment.nod, moment.reach, moment.mouth) == (0, 0, "smile")


def test_she_blinks_briefly_and_regularly():
    assert LINE.at(1.0).blink == 0
    assert LINE.at(1.65).blink == 1 and LINE.at(1.8).blink == 0
    assert LINE.at(1.65 + 3.4).blink == 1
