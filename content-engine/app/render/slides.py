"""Self-study slides as a PDF, in the same look as the web app (keep the colours in sync with frontend/app/tokens.css).

Text sizes are fixed and comfortable. A slide that does not fit is reported by crowded_slides so the model can
split it; nothing is ever shrunk.
"""
from __future__ import annotations

from html import escape
from pathlib import Path

from weasyprint import HTML
from weasyprint.text.fonts import FontConfiguration

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"

PAPER, PAPER_2, INK, MUTED = "#fbfbf5", "#f4f3ea", "#0d172f", "#535b6c"
YELLOW, CORAL, BLUE, MINT = "#ffdc3a", "#fd736d", "#245fd4", "#6ce6ab"


def _mix(colour: str, amount: float, base: str = PAPER) -> str:
    c, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5)), (int(base[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x * amount + y * (1 - amount)):02x}" for x, y in zip(c, b))


YELLOW_TINT, CORAL_TINT = _mix(YELLOW, 0.32), _mix(CORAL, 0.26)

MARK = (f'<svg viewBox="0 0 32 32"><rect x="0" y="0" width="18" height="14" rx="4" fill="{YELLOW}"/>'
        f'<rect x="20" y="0" width="12" height="14" rx="4" fill="{CORAL}"/>'
        f'<rect x="0" y="16" width="12" height="16" rx="4" fill="{MINT}"/>'
        f'<rect x="14" y="16" width="18" height="16" rx="4" fill="{BLUE}"/></svg>')

CSS = f"""
@font-face {{ font-family: "Lexend"; src: url("file://{FONTS}/Lexend.ttf"); }}
@font-face {{ font-family: "Figtree"; src: url("file://{FONTS}/Figtree.ttf"); }}
@page {{ size: 1280px 720px; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; overflow-wrap: break-word; font-family: Figtree, sans-serif; color: {INK}; background: {PAPER}; }}
.page {{ position: relative; width: 1280px; height: 720px; break-after: page; border-top: 16px solid {BLUE};
  padding: 48px 80px 0; background: {PAPER}; }}
h1, h2 {{ font-family: Lexend, sans-serif; font-weight: 700; letter-spacing: -0.02em; margin: 0; line-height: 1.15; }}
.foot {{ position: absolute; left: 80px; right: 80px; bottom: 28px; display: flex; justify-content: space-between;
  align-items: center; font-size: 16px; font-weight: 500; color: {MUTED}; }}
.foot .who {{ display: flex; align-items: center; gap: 10px; white-space: nowrap; }} .foot svg {{ width: 24px; height: 24px; }}
.cover {{ display: flex; align-items: center; justify-content: space-between; padding-top: 0; }}
.cover .text {{ width: 700px; }} .cover h1 {{ font-size: 64px; margin: 18px 0 26px; }}
.cover .tag {{ display: inline-block; padding: 6px 16px; border-radius: 999px; background: {BLUE}; color: {PAPER};
  font: 600 18px Figtree, sans-serif; }}
.cover .sub {{ font-size: 26px; font-weight: 500; color: {MUTED}; }} .cover svg.big {{ width: 380px; height: 380px; }}
h2 {{ font-size: 42px; max-width: 1080px; margin-bottom: 28px; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 44px; align-items: start; }}
.grid.one {{ grid-template-columns: 1fr; max-width: 900px; }} .col {{ display: grid; gap: 22px; align-content: start; }}
ul {{ margin: 0; padding: 0; list-style: none; display: grid; gap: 16px; }}
li {{ position: relative; padding-left: 32px; font-size: 28px; font-weight: 500; line-height: 1.35; }}
li::before {{ content: ""; position: absolute; left: 0; top: 12px; width: 15px; height: 15px; border-radius: 4px; background: {BLUE}; }}
.box {{ border-radius: 22px; padding: 20px 26px; font-size: 24px; line-height: 1.45; }}
.box .label {{ display: block; margin-bottom: 8px; font: 700 16px Lexend, sans-serif; color: {MUTED}; }}
.plain {{ background: {PAPER_2}; }} .example {{ background: {YELLOW_TINT}; }} .check {{ background: {CORAL_TINT}; }}
.check .answer {{ margin-top: 12px; padding-top: 12px; border-top: 2px solid {CORAL}; font-weight: 600; }}
"""


def _foot(deck_title: str, label: str) -> str:
    return (f'<div class="foot"><span class="who">{MARK}<span>Mosaic</span><span>{escape(deck_title)}</span></span>'
            f"<span>{escape(label)}</span></div>")


def _slide(slide: dict, number: int, total: int, deck_title: str) -> str:
    boxes = []
    if slide["explanation"].strip():
        boxes.append(f'<div class="box plain"><span class="label">In plain words</span>{escape(slide["explanation"])}</div>')
    if slide["example"].strip():
        boxes.append(f'<div class="box example"><span class="label">Example</span>{escape(slide["example"])}</div>')
    if slide["question"].strip():
        boxes.append(f'<div class="box check"><span class="label">Check yourself</span>{escape(slide["question"])}'
                     f'<div class="answer">Answer: {escape(slide["answer"])}</div></div>')
    points = f'<ul>{"".join(f"<li>{escape(p)}</li>" for p in slide["bullets"])}</ul>' if slide["bullets"] else ""
    if points:
        left, right = [points], boxes
    else:
        left, right = boxes[:1], boxes[1:]
    cols = "".join(f'<div class="col">{"".join(items)}</div>' for items in (left, right) if items)
    layout = "grid" if left and right else "grid one"
    return f'<section class="page"><h2>{escape(slide["title"])}</h2><div class="{layout}">{cols}</div>{_foot(deck_title, f"{number} / {total}")}</section>'


def _cover(deck_title: str, grade: int, subject: str) -> str:
    subtitle = f"Grade {grade}, {subject.replace('-', ' ').capitalize()}"
    big = MARK.replace("<svg ", '<svg class="big" ', 1)
    return (f'<section class="page cover"><div class="text"><span class="tag">Self-study slides</span>'
            f'<h1>{escape(deck_title)}</h1><div class="sub">{escape(subtitle)}</div></div>{big}</section>')


def _document(deck_title: str, pages: str) -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{escape(deck_title)}</title>'
            f"<style>{CSS}</style></head><body>{pages}</body></html>")


_fonts: FontConfiguration | None = None


def _font_config() -> FontConfiguration:
    global _fonts
    if _fonts is None:
        _fonts = FontConfiguration()
    return _fonts


def _fits(slide: dict) -> bool:
    html = _document("x", _slide(slide, 1, 1, "x"))
    return len(HTML(string=html, base_url=str(FONTS)).render(font_config=_font_config()).pages) == 1


def crowded_slides(slides: list[dict]) -> list[int]:
    """Numbers (from 1) of the slides whose text does not fit one page at the comfortable size."""
    return [i + 1 for i, slide in enumerate(slides) if not _fits(slide)]


_EMPTY = {"bullets": [], "explanation": "", "example": "", "question": "", "answer": ""}


def split_crowded(slides: list[dict]) -> list[dict]:
    """Split every slide that does not fit into consecutive slides (points, then example, then question).

    Nothing is shrunk and no text is dropped; a slide that fits is returned unchanged.
    """
    out: list[dict] = []
    for slide in slides:
        if _fits(slide):
            out.append(slide)
            continue
        parts = []
        if slide["bullets"] or slide["explanation"]:
            first = {"bullets": slide["bullets"], "explanation": slide["explanation"]}
            if slide["bullets"] and slide["explanation"] and not _fits({**_EMPTY, "title": slide["title"], **first}):
                parts += [{"bullets": slide["bullets"]}, {"explanation": slide["explanation"]}]
            else:
                parts.append(first)
        if slide["example"]:
            parts.append({"example": slide["example"]})
        if slide["question"]:
            parts.append({"question": slide["question"], "answer": slide["answer"]})
        pieces: list[dict] = []
        for part in parts:
            if pieces and _fits({**_EMPTY, "title": slide["title"], **pieces[-1], **part}):
                pieces[-1] = {**pieces[-1], **part}
            else:
                pieces.append(part)
        for n, piece in enumerate(pieces):
            title = slide["title"] if n == 0 else f"{slide['title'][:38].rstrip()} (continued)"
            out.append({**_EMPTY, **piece, "title": title})
    return out


def render_slides_pdf(body: dict, grade: int, subject: str, out: Path) -> None:
    """Write the deck (body as built by SlidesDraft.body) to a 16:9 PDF with a cover page."""
    slides, deck_title = body["slides"], body["deck_title"]
    pages = _cover(deck_title, grade, subject) + "".join(
        _slide(s, i + 1, len(slides), deck_title) for i, s in enumerate(slides))
    out.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=_document(deck_title, pages), base_url=str(FONTS)).write_pdf(str(out), font_config=_font_config())
