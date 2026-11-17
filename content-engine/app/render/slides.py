"""Self-study slides as a PDF, in the same look as the web app (keep the colours in sync with frontend/app/tokens.css).

Text sizes are fixed and comfortable. A slide that does not fit is reported by crowded_slides so the model can
split it; nothing is ever shrunk.
"""
from __future__ import annotations

import math
import re
from html import escape
from pathlib import Path

from weasyprint import HTML
from weasyprint.text.fonts import FontConfiguration

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
ICONS = Path(__file__).resolve().parents[1] / "assets" / "icons"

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
body {{ margin: 0; overflow-wrap: anywhere; font-family: Figtree, sans-serif; color: {INK}; background: {PAPER}; }}
.page {{ position: relative; width: 1280px; height: 720px; break-after: page; border-top: 16px solid {BLUE};
  padding: 48px 80px 0; background: linear-gradient(180deg, #f4f7ff 0%, {PAPER} 38%, #fcf7e6 100%); overflow: hidden; }}
.num {{ position: absolute; top: 40px; right: 60px; width: 56px; height: 56px; border-radius: 16px; background: {YELLOW};
  border-bottom: 5px solid #d9b400; font: 700 24px/51px Lexend, sans-serif; text-align: center; }}
.bar {{ position: absolute; left: 80px; right: 80px; bottom: 66px; display: flex; gap: 6px; }}
.bar i {{ flex: 1; height: 6px; border-radius: 3px; background: {_mix(INK, 0.10)}; }} .bar i.done {{ background: {BLUE}; }} .bar i.now {{ background: {CORAL}; }}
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
li:nth-child(4n+2)::before {{ background: {CORAL}; }} li:nth-child(4n+3)::before {{ background: {MINT}; }} li:nth-child(4n+4)::before {{ background: {YELLOW}; }}
.box {{ border-radius: 22px; padding: 20px 26px; font-size: 24px; line-height: 1.45; border-bottom: 6px solid rgba(13, 23, 47, 0.14); }}
.box .label {{ display: block; margin-bottom: 8px; font: 700 16px Lexend, sans-serif; color: {MUTED}; }}
.plain {{ background: {PAPER_2}; }} .example {{ background: {YELLOW_TINT}; }} .check {{ background: {CORAL_TINT}; }}
.check .answer {{ margin-top: 12px; padding-top: 12px; border-top: 2px solid {CORAL}; font-weight: 600; }}

.stage {{ position: relative; height: 470px; }}
.eyebrow {{ display: inline-block; padding: 5px 14px; border-radius: 999px; background: {_mix(INK, 0.08)}; font: 700 16px Lexend, sans-serif;
  letter-spacing: 0.04em; text-transform: uppercase; color: {MUTED}; margin-bottom: 14px; }}
.take {{ position: absolute; left: 0; right: 0; bottom: 0; padding: 18px 28px; border-radius: 20px; background: {INK}; color: {PAPER};
  font: 600 28px/1.3 Lexend, sans-serif; border-bottom: 6px solid rgba(255, 255, 255, 0.18); }}
.ic {{ width: 100%; height: 100%; }}

.claim {{ display: grid; grid-template-columns: 250px minmax(0, 1fr); align-items: center; gap: 56px; height: 470px; }}
.claim .tile {{ width: 250px; height: 250px; border-radius: 56px; background: {YELLOW}; border-bottom: 12px solid #d9b400; padding: 62px; }}
.claim .tile.n {{ display: flex; align-items: center; justify-content: center; font: 700 120px Lexend, sans-serif; padding: 0; }}
.claim .mark {{ width: 250px; height: 250px; }}
.claim h3 {{ margin: 0 0 18px; font: 700 62px/1.12 Lexend, sans-serif; letter-spacing: -0.02em; }}
.claim p {{ margin: 0; font-size: 32px; line-height: 1.4; color: {MUTED}; font-weight: 500; }}

.flow {{ display: grid; align-items: stretch; gap: 0; height: 300px; }}
.flow .st {{ border-radius: 24px; padding: 22px 20px; background: #fff; border-bottom: 8px solid var(--c); display: flex; flex-direction: column; justify-content: center; gap: 18px; }}
.flow .no {{ width: 56px; height: 56px; border-radius: 16px; background: var(--c); font: 700 28px/56px Lexend, sans-serif; text-align: center; color: {INK}; }}
.flow .tx {{ font-size: 28px; line-height: 1.25; font-weight: 600; }}
.flow .ar {{ width: 44px; align-self: center; height: 0; border-top: 6px solid {INK}; position: relative; margin: 0 4px; }}
.flow .ar::after {{ content: ""; position: absolute; right: -4px; top: -15px; border-left: 20px solid {INK}; border-top: 12px solid transparent; border-bottom: 12px solid transparent; }}

.cmp {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 32px; height: 330px; }}
.cmp .side {{ border-radius: 26px; padding: 26px 30px; border-bottom: 8px solid rgba(13, 23, 47, 0.14); }}
.cmp .side h4 {{ margin: 0 0 16px; font: 700 34px Lexend, sans-serif; }}
.cmp .a {{ background: {YELLOW_TINT}; }} .cmp .b {{ background: {_mix(BLUE, 0.16)}; }}
.cmp ul {{ gap: 12px; }} .cmp li {{ font-size: 28px; }}

.fm {{ height: 330px; display: flex; flex-direction: column; align-items: center; }}
.fm .big {{ white-space: nowrap; padding: 24px 64px; border-radius: 30px; background: #fff; border-bottom: 10px solid {BLUE}; font: 700 80px/1.1 Lexend, sans-serif; letter-spacing: -0.01em; }}
.fm .lg {{ margin-top: 30px; display: grid; grid-template-columns: 1fr 1fr; gap: 14px 40px; width: 100%; }}
.fm .lg div {{ display: flex; align-items: center; gap: 16px; font-size: 26px; font-weight: 500; }}
.fm .lg b {{ flex: none; min-width: 66px; padding: 8px 12px; border-radius: 14px; background: {YELLOW}; text-align: center; font: 700 28px Lexend, sans-serif; }}

.ex {{ display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 2fr) minmax(0, 1fr); gap: 22px; height: 400px; align-items: stretch; }}
.ex .col {{ border-radius: 26px; padding: 22px 26px; display: block; }}
.ex .col h4 {{ margin: 0 0 14px; font: 700 18px Lexend, sans-serif; letter-spacing: 0.05em; text-transform: uppercase; color: {MUTED}; }}
.ex .g {{ background: {YELLOW_TINT}; }} .ex .s {{ background: #fff; }} .ex .r {{ background: {BLUE}; color: {PAPER}; }}
.ex .r h4 {{ color: {_mix(PAPER, 0.7, BLUE)}; }} .ex .r .res {{ font: 700 44px/1.2 Lexend, sans-serif; }}
.ex ul {{ gap: 10px; }} .ex li {{ font-size: 23px; }}
.ex ol {{ margin: 0; padding: 0; list-style: none; display: grid; gap: 14px; counter-reset: n; }}
.ex ol li {{ padding-left: 54px; counter-increment: n; font-size: 23px; }}
.ex ol li::before {{ content: counter(n); left: 0; top: 0; width: 38px; height: 38px; border-radius: 12px; background: {CORAL}; font: 700 22px/38px Lexend, sans-serif; text-align: center; }}

.dg {{ position: relative; height: 330px; }}
.dg svg.lines {{ position: absolute; left: 0; top: 0; width: 1120px; height: 330px; }}
.dg .hub {{ position: absolute; width: 250px; height: 110px; border-radius: 30px; background: {YELLOW}; border-bottom: 8px solid #d9b400; display: flex; align-items: center; justify-content: center;
  text-align: center; font: 700 30px/1.15 Lexend, sans-serif; padding: 10px; }}
.dg .pt {{ position: absolute; width: 250px; height: 64px; border-radius: 20px; background: #fff; border-bottom: 6px solid var(--c); display: flex; align-items: center; justify-content: center;
  text-align: center; font: 600 24px/1.15 Figtree, sans-serif; padding: 6px 12px; }}

.ck {{ display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 40px; align-items: stretch; height: 470px; }}
.ck .q {{ width: 190px; height: 190px; border-radius: 48px; background: {CORAL}; border-bottom: 10px solid #d65750; font: 700 130px/180px Lexend, sans-serif; text-align: center; }}
.ck {{ align-items: center; }}
.ck .body {{ min-width: 0; display: flex; flex-direction: column; gap: 24px; }}
.ck .eyebrow {{ align-self: flex-start; }}
.ck .qq, .ck .aa {{ width: 100%; max-width: 100%; }}
.ck .qq {{ font: 700 44px/1.25 Lexend, sans-serif; letter-spacing: -0.01em; }}
.ck .aa {{ padding: 22px 28px; border-radius: 22px; background: {CORAL_TINT}; font-size: 30px; line-height: 1.35; font-weight: 600; border-bottom: 6px solid rgba(13, 23, 47, 0.14); }}
.ck .aa span {{ display: block; margin-bottom: 6px; font: 700 16px Lexend, sans-serif; letter-spacing: 0.05em; text-transform: uppercase; color: {MUTED}; }}
"""


def _icon(name: str, colour: str = INK) -> str:
    """A bundled icon as inline SVG in one colour, or an empty string when there is none."""
    path = ICONS / f"{name}.svg"
    if name == "none" or not re.fullmatch(r"[a-z0-9-]+", name) or not path.is_file():
        return ""
    svg = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S).replace("currentColor", colour)
    return svg.replace("<svg", '<svg class="ic"', 1)


def _foot(deck_title: str, label: str) -> str:
    return (f'<div class="foot"><span class="who">{MARK}<span>Mosaic</span><span>{escape(deck_title)}</span></span>'
            f"<span>{escape(label)}</span></div>")


_COLOURS = [YELLOW, CORAL, MINT, BLUE]


def _li(items: list[str]) -> str:
    return f'<ul>{"".join(f"<li>{escape(x)}</li>" for x in items)}</ul>'


def _claim(slide: dict, v: dict, number: int, total: int) -> str:
    first, last = number == 1, number == total
    label = "Today's question" if first else "You can now" if last else ""
    icon = _icon(v.get("icon", "none"))
    tile = f'<div class="tile">{icon}</div>' if icon else f'<div class="mark">{MARK}</div>'
    eyebrow = f'<span class="eyebrow">{label}</span><br>' if label else ""
    return f'<div class="claim">{tile}<div>{eyebrow}<h3>{escape(slide["title"])}</h3><p>{escape(v["line"])}</p></div></div>'


def _flow(v: dict) -> str:
    steps = []
    for i, text in enumerate(v["steps"]):
        steps.append(f'<div class="st" style="--c:{_COLOURS[i % 4]}"><div class="no">{i + 1}</div><div class="tx">{escape(text)}</div></div>')
    columns = " 44px ".join(["minmax(0, 1fr)"] * len(steps))
    return (f'<div class="stage"><div class="flow" style="grid-template-columns: {columns}">{"<div class=ar></div>".join(steps)}</div>'
            f'<div class="take">{escape(v["takeaway"])}</div></div>')


def _compare(v: dict) -> str:
    sides = "".join(f'<div class="side {c}"><h4>{escape(t)}</h4>{_li(items)}</div>'
                    for c, t, items in (("a", v["left_title"], v["left_items"]), ("b", v["right_title"], v["right_items"])))
    return f'<div class="stage"><div class="cmp">{sides}</div><div class="take">{escape(v["takeaway"])}</div></div>'


def _formula(v: dict) -> str:
    legend = "".join(f'<div><b>{escape(x["symbol"])}</b><span>{escape(x["meaning"])}</span></div>' for x in v["legend"])
    size = 80 if len(v["formula"]) <= 16 else 62 if len(v["formula"]) <= 26 else 46 if len(v["formula"]) <= 32 else 34
    return (f'<div class="stage"><div class="fm"><div class="big" style="font-size:{size}px">{escape(v["formula"])}</div><div class="lg">{legend}</div></div>'
            f'<div class="take">{escape(v["takeaway"])}</div></div>')


def _example(v: dict) -> str:
    steps = "".join(f"<li>{escape(x)}</li>" for x in v["steps"])
    big = "" if len(v["result"]) <= 40 else ' style="font-size:28px"'
    return (f'<div class="ex"><div class="col g"><h4>Given</h4>{_li(v["given"])}</div>'
            f'<div class="col s"><h4>Working</h4><ol>{steps}</ol></div>'
            f'<div class="col r"><h4>So</h4><div class="res"{big}>{escape(v["result"])}</div></div></div>')


def _diagram(v: dict) -> str:
    """A subject in the middle with its parts around it, placed on an ellipse starting at the top."""
    width, height, cx, cy, rx, ry = 1120, 330, 560, 150, 410, 118
    parts, lines, n = [], [], len(v["parts"])
    for i, text in enumerate(v["parts"]):
        ang = math.pi / 2 - i * math.tau / n
        x, y = cx + rx * math.cos(ang), cy - ry * math.sin(ang)
        lines.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.0f}" y2="{y:.0f}" stroke="{MUTED}" stroke-width="4" stroke-linecap="round"/>')
        parts.append(f'<div class="pt" style="--c:{_COLOURS[(i + 1) % 4]};left:{x - 125:.0f}px;top:{y - 32:.0f}px">{escape(text)}</div>')
    return (f'<div class="stage"><div class="dg"><svg class="lines" viewBox="0 0 {width} {height}">{"".join(lines)}</svg>'
            f'<div class="hub" style="left:{cx - 125}px;top:{cy - 55}px">{escape(v["center"])}</div>{"".join(parts)}</div>'
            f'<div class="take">{escape(v["takeaway"])}</div></div>')


def _check(slide: dict) -> str:
    q = len(slide["question"])
    qsize = 44 if q <= 60 else 36 if q <= 110 else 30
    asize = 30 if len(slide["answer"]) <= 80 else 26
    return (f'<div class="ck"><div class="q">?</div><div class="body"><span class="eyebrow">Check yourself</span>'
            f'<div class="qq" style="font-size:{qsize}px">{escape(slide["question"])}</div>'
            f'<div class="aa" style="font-size:{asize}px"><span>Answer</span>{escape(slide["answer"])}</div></div></div>')


def _layout(slide: dict, number: int, total: int) -> str:
    v = slide.get("visual", {})
    return {"claim": lambda: _claim(slide, v, number, total), "flow": lambda: _flow(v), "compare": lambda: _compare(v),
            "formula": lambda: _formula(v), "example": lambda: _example(v), "diagram": lambda: _diagram(v),
            "check": lambda: _check(slide)}[slide["layout"]]()


def _slide(slide: dict, number: int, total: int, deck_title: str) -> str:
    if slide.get("layout"):
        title = "" if slide["layout"] in ("claim", "check") else f'<h2>{escape(slide["title"])}</h2>'
        bar = "".join(f'<i class="{"done" if k < number - 1 else "now" if k == number - 1 else ""}"></i>' for k in range(total))
        return (f'<section class="page">{title}{_layout(slide, number, total)}<div class="num">{number}</div>'
                f'<div class="bar">{bar}</div>{_foot(deck_title, f"{number} / {total}")}</section>')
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
    bar = "".join(f'<i class="{"done" if k < number - 1 else "now" if k == number - 1 else ""}"></i>' for k in range(total))
    return (f'<section class="page"><h2>{escape(slide["title"])}</h2><div class="{layout}">{cols}</div>'
            f'<div class="num">{number}</div><div class="bar">{bar}</div>{_foot(deck_title, f"{number} / {total}")}</section>')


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


def _right_edge(page) -> float:
    """The furthest right any box on the page reaches, in pixels."""
    edge, stack = 0.0, [page._page_box]
    while stack:
        box = stack.pop()
        if hasattr(box, "position_x") and hasattr(box, "margin_width"):
            edge = max(edge, box.position_x + box.margin_width())
        stack.extend(getattr(box, "children", []))
    return edge


def _fits(slide: dict) -> bool:
    """One page, and nothing running off its right edge (text that cannot wrap does not make a second page)."""
    html = _document("x", _slide(slide, 1, 1, "x"))
    pages = HTML(string=html, base_url=str(FONTS)).render(font_config=_font_config()).pages
    return len(pages) == 1 and _right_edge(pages[0]) <= 1282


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
