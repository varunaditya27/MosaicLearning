from __future__ import annotations

import subprocess

from app.generate.models import SlidesDraft
from app.llm.mock import _REPLIES
from app.render.slides_pdf import crowded_slides, render_slides_pdf, split_crowded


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


def test_a_crowded_slide_is_split_into_consecutive_slides_without_losing_text():
    data = deck()
    crowded = {"title": "Newton's second law and friction", "key_points": [sentence(90)] * 4, "explanation": sentence(260),
               "example": sentence(320), "question": sentence(200), "answer": sentence(200)}
    data["slides"][4] = crowded
    result = SlidesDraft.model_validate(data).body()["slides"]
    assert len(result) > len(data["slides"])
    assert crowded_slides(result) == []  # every slide now fits at the comfortable size
    pieces = [s for s in result if s["title"].startswith("Newton's second law and fr")]
    assert pieces[0]["title"] == crowded["title"] and all(p["title"].endswith("(continued)") for p in pieces[1:])
    assert [b for p in pieces for b in p["bullets"]] == crowded["key_points"]
    for field in ("explanation", "example", "question", "answer"):
        assert "".join(p[field] for p in pieces) == crowded[field]


def test_slides_that_already_fit_are_left_alone():
    body = SlidesDraft.model_validate(deck()).body()["slides"]
    assert split_crowded(body) == body


def test_crowded_slides_reports_only_the_slides_that_do_not_fit():
    ok = SlidesDraft.model_validate(deck()).body()["slides"][0]
    bad = {**ok, "bullets": [sentence(90)] * 4, "explanation": sentence(260), "example": sentence(320)}
    assert crowded_slides([ok, bad, ok]) == [2]


def test_unbroken_strings_wrap_instead_of_running_off_the_page(tmp_path):
    slide = {"title": "T" * 50, "bullets": ["B" * 90] * 2, "explanation": "E" * 200, "example": "", "question": "", "answer": ""}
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
