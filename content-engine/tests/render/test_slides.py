from __future__ import annotations

import subprocess

import pytest
from pydantic import ValidationError

from app.generate.models import SlidesDraft
from app.llm.mock import _REPLIES
from app.render.slides import crowded_slides, render_slides_pdf, split_crowded


def pages(pdf) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    return int(next(line.split()[1] for line in out.splitlines() if line.startswith("Pages:")))


def sentence(n: int) -> str:
    return ("The water keeps moving between sea, sky and land. " * 20)[:n].rstrip()


def deck(**override) -> dict:
    data = {"deck_title": "The Water Cycle", "slides": [dict(s) for s in _REPLIES["SlidesDraft"]["slides"]]}
    data.update(override)
    return data


def test_deck_renders_one_page_per_slide_plus_a_cover(tmp_path):
    body = SlidesDraft.model_validate(deck()).body()
    render_slides_pdf(body, 8, "physics", tmp_path / "deck.pdf")
    assert pages(tmp_path / "deck.pdf") == len(body["slides"]) + 1


def legacy(**fields) -> dict:
    """A slide in the original shape, with no layout: what older stored decks look like."""
    return {"title": "T", "bullets": [], "explanation": "", "example": "", "question": "", "answer": "", **fields}


def test_a_crowded_legacy_slide_is_split_into_consecutive_slides_without_losing_text():
    crowded = legacy(title="Newton's second law and friction", bullets=[sentence(90)] * 4, explanation=sentence(260),
                     example=sentence(320), question=sentence(200), answer=sentence(200))
    result = split_crowded([crowded])
    assert len(result) > 1
    assert crowded_slides(result) == []  # every slide now fits at the comfortable size
    assert result[0]["title"] == crowded["title"] and all(p["title"].endswith("(continued)") for p in result[1:])
    assert [b for p in result for b in p["bullets"]] == crowded["bullets"]
    for field in ("explanation", "example", "question", "answer"):
        assert "".join(p[field] for p in result) == crowded[field]


def test_slides_that_already_fit_are_left_alone():
    body = SlidesDraft.model_validate(deck()).body()["slides"]
    assert split_crowded(body) == body


def test_crowded_slides_reports_only_the_slides_that_do_not_fit():
    ok = SlidesDraft.model_validate(deck()).body()["slides"][0]
    bad = legacy(bullets=[sentence(90)] * 4, explanation=sentence(260), example=sentence(320))
    assert crowded_slides([ok, bad, ok]) == [2]


def words(n: int) -> str:
    """Ordinary text of exactly n characters: real words with spaces, the kind a model writes."""
    return ("measure the water each hour and write it down " * 8)[:n].rstrip()


# The largest slide each layout can hold. The model's limits are meant to guarantee that nothing here runs off the page.
FULL = {
    "claim": {"kind": "claim", "title": words(50), "line": words(120), "icon": "droplet"},
    "flow": {"kind": "flow", "title": words(50), "steps": [words(38)] * 5, "takeaway": words(90)},
    "compare": {"kind": "compare", "title": words(50), "left_title": words(24), "left_items": [words(44)] * 4, "right_title": words(24),
                "right_items": [words(44)] * 4, "takeaway": words(90)},
    "formula": {"kind": "formula", "title": words(50), "formula": "x = " + "y + " * 8 + "z", "legend": [{"symbol": "S" * 6, "meaning": words(40)}] * 4,
                "takeaway": words(90)},
    "example": {"kind": "example", "title": words(50), "given": [words(44)] * 4, "steps": [words(70)] * 4, "result": words(80)},
    "diagram": {"kind": "diagram", "title": words(50), "center": words(24), "parts": [words(30)] * 6, "takeaway": words(90)},
    "check": {"kind": "check", "title": words(50), "question": words(160), "answer": words(160)},
}


@pytest.mark.parametrize("layout", sorted(FULL))
def test_the_fullest_slide_of_every_layout_still_fits_its_page(layout):
    from app.generate.models.slides import _legacy, _visual
    from pydantic import TypeAdapter
    from app.generate.models.slides import Slide

    s = TypeAdapter(Slide).validate_python(FULL[layout])
    slide = {**_legacy(s), "layout": s.kind, "visual": _visual(s)}
    assert crowded_slides([slide]) == []


def test_a_check_slide_with_a_long_ordinary_question_stays_on_the_page():
    """A real question wraps at word breaks. It once ran off the right edge while still counting as one page."""
    question = "What happens to a ball that is rolling across a smooth floor when no unbalanced force acts on it at all?"
    slide = {**legacy(title="Check", question=question, answer="It keeps moving at a constant speed in a straight line."),
             "layout": "check", "visual": {}}
    assert crowded_slides([slide]) == []


@pytest.mark.parametrize("layout", sorted(FULL))
def test_a_word_too_long_to_wrap_never_runs_off_the_right_edge(layout):
    """Worst case for width: every field is one unbroken token. It may make a slide tall, but never wider than the page."""
    from weasyprint import HTML
    from pydantic import TypeAdapter
    from app.generate.models.slides import Slide, _legacy, _visual
    from app.render.slides import FONTS, _document, _font_config, _right_edge, _slide

    def long(value):
        if isinstance(value, str):
            return value.replace(" ", "") if len(value) > 10 else value
        if isinstance(value, list):
            return [long(x) for x in value]
        return {k: long(x) for k, x in value.items()} if isinstance(value, dict) else value

    s = TypeAdapter(Slide).validate_python(long(FULL[layout]))
    slide = {**_legacy(s), "layout": s.kind, "visual": _visual(s)}
    page = HTML(string=_document("x", _slide(slide, 1, 1, "x")), base_url=str(FONTS)).render(font_config=_font_config()).pages[0]
    assert _right_edge(page) <= 1282


def test_text_that_cannot_wrap_is_reported_as_not_fitting():
    from weasyprint import HTML
    from app.render.slides import _right_edge

    page = HTML(string="<div style='width: 2000px'>x</div>").render().pages[0]
    assert _right_edge(page) > 1282


def test_a_deck_needs_a_question_first_a_close_last_practice_and_variety():
    data = deck()
    data["slides"][0] = {**data["slides"][1]}
    with pytest.raises(ValidationError, match="first slide must be a claim"):
        SlidesDraft.model_validate(data)
    data = deck()
    diagram = next(x for x in data["slides"] if x["kind"] == "diagram")
    data["slides"] = [dict(diagram, title="More parts") if x["kind"] == "check" else x for x in data["slides"]]
    with pytest.raises(ValidationError, match="at least 2 slides must be check"):
        SlidesDraft.model_validate(data)
    data = deck()
    data["slides"] = [x if x["kind"] in ("claim", "check", "flow") else {**data["slides"][1], "title": "Another flow"} for x in data["slides"]]
    with pytest.raises(ValidationError, match="at least 4 different layouts"):
        SlidesDraft.model_validate(data)


def test_the_same_layout_three_times_in_a_row_is_refused():
    data = deck()
    compare = data["slides"][3]
    data["slides"][3:6] = [dict(compare, title=f"Compare {i}") for i in range(3)]
    with pytest.raises(ValidationError, match="vary them"):
        SlidesDraft.model_validate(data)


def test_every_stored_slide_keeps_the_original_fields_within_the_contract_limits():
    for slide in SlidesDraft.model_validate(deck()).body()["slides"]:
        assert slide["layout"] in ("claim", "flow", "compare", "formula", "example", "diagram", "check")
        assert len(slide["bullets"]) <= 4 and all(len(b) <= 90 for b in slide["bullets"])
        assert len(slide["explanation"]) <= 260 and len(slide["example"]) <= 320
        assert len(slide["question"]) <= 200 and len(slide["answer"]) <= 200 and bool(slide["question"]) == bool(slide["answer"])


def test_unbroken_strings_wrap_instead_of_running_off_the_page(tmp_path):
    slide = legacy(title="T" * 50, bullets=["B" * 90] * 2, explanation="E" * 200)
    render_slides_pdf({"deck_title": "D" * 70, "slides": [slide]}, 6, "science", tmp_path / "x.pdf")
    assert pages(tmp_path / "x.pdf") == 2


def test_text_is_escaped_in_the_pdf_source(tmp_path):
    body = SlidesDraft.model_validate(deck()).body()
    body["slides"][0]["title"] = "<script>alert(1)</script> & more"
    render_slides_pdf(body, 6, "science", tmp_path / "x.pdf")
    assert pages(tmp_path / "x.pdf") == len(body["slides"]) + 1


def test_every_page_of_the_pdf_is_light(tmp_path):
    """The deck is light-themed only: no page may have a dark background, whatever the colours used."""
    from PIL import Image

    body = SlidesDraft.model_validate(deck()).body()
    render_slides_pdf(body, 8, "physics", tmp_path / "deck.pdf")
    subprocess.run(["pdftoppm", "-r", "30", "-png", str(tmp_path / "deck.pdf"), str(tmp_path / "pg")], check=True)
    images = sorted(tmp_path.glob("pg-*.png"))
    assert len(images) == len(body["slides"]) + 1
    for path in images:
        pixels = list(Image.open(path).convert("L").getdata())
        assert sum(pixels) / len(pixels) > 225, f"{path.name} is not a light page"
        assert min(Image.open(path).convert("L").getpixel((x, y)) for x in (5, 50) for y in (40, 60)) > 200  # page corners
