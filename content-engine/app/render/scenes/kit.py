"""Colours, fonts and small drawing helpers shared by every scene template."""

import math
import os
import re
import tempfile
import textwrap
from pathlib import Path

from manim import (DOWN, Dot, LEFT, RIGHT, RoundedRectangle, SVGMobject, Text, UP, VGroup)
import manimpango


# Brand colours of the web app (daylight white, blue-black ink and the four tile colours) so videos match it.
BG = "#fbfbf5"
FG = "#0d172f"
MUTED = "#535b6c"
YELLOW = "#ffdc3a"
CORAL = "#fd736d"
BLUE = "#245fd4"
MINT = "#6ce6ab"
TILES = [YELLOW, CORAL, MINT, BLUE]
TITLE_FONT, BODY_FONT, HAND_FONT = "Lexend", "Figtree", "Caveat"  # the web app's fonts, and a handwriting face for labels
HAND_SCALE = 1.3  # Caveat is small for its size, so labels set in it are enlarged to look as big as the other text
FONTS = Path(os.environ.get("FONT_DIR", Path(__file__).resolve().parents[2] / "assets" / "fonts"))
ICONS = Path(os.environ.get("ICON_DIR", Path(__file__).resolve().parents[2] / "assets" / "icons"))
AREA_W, AREA_H, AREA_Y = 11.6, 4.9, -0.55
POP_SECONDS, LEAD, STAY_LIT, RELAX_SECONDS = 0.5, 0.2, 1.6, 0.4  # a part starts popping LEAD before its word
DIM = 0.45  # opacity of the parts already shown while a new one is highlighted
FOCUS_KINDS = {"diagram", "cycle", "flow", "timeline", "compare", "forces"}  # pictures spread wide enough for a camera move
FOCUS_ZOOM, FOCUS_PAN, FOCUS_MARGIN = 0.9, 0.2, 0.3  # share of the frame kept, share of the way to the part, spare room

for font_file in FONTS.glob("*.ttf"):
    manimpango.register_font(str(font_file))


def clean(text: str) -> str:
    return "".join(ch for ch in text if ch.isprintable()).strip()


def label(text: str, size: int, width: int, color: str = FG, weight: str = "NORMAL", font: str = BODY_FONT) -> Text:
    return Text("\n".join(textwrap.wrap(clean(text), width)) or " ", font_size=size, color=color, weight=weight, font=font)


def heading(text: str, size: int, width: int, color: str = FG) -> Text:
    return label(text, size, width, color, "BOLD", TITLE_FONT)


def tag(text: str, size: int, width: int, color: str = FG, weight: str = "BOLD") -> Text:
    """A label on a picture, in handwriting."""
    return label(text, round(size * HAND_SCALE), round(width * 1.1), color, weight, HAND_FONT)


def fit(mob, max_w: float = AREA_W, max_h: float = AREA_H):
    if mob.width > max_w:
        mob.scale_to_fit_width(max_w)
    if mob.height > max_h:
        mob.scale_to_fit_height(max_h)
    return mob


def dimmed(group):
    """A copy of `group` with every fill and stroke made fainter. Outlines keep no fill, so this scales opacities
    instead of setting them (set_opacity would give an outline-only shape a grey fill)."""
    faint = group.copy()
    for piece in faint.family_members_with_points():
        piece.set_fill(opacity=piece.get_fill_opacity() * DIM)
        piece.set_stroke(opacity=piece.get_stroke_opacity() * DIM)
    return faint


def part(group, focus=None):
    """One revealable piece. The ring and camera aim at `focus`: one object, a list of objects (each gets a ring),
    or by default the whole group."""
    return group, focus if focus is not None else group


def number(value: float) -> str:
    return f"{value:g}"


def edge_point(centre, width: float, height: float, toward):
    """Where the line from a box's centre towards `toward` leaves the box."""
    dx, dy = toward[0] - centre[0], toward[1] - centre[1]
    t = min((width / 2) / abs(dx) if dx else math.inf, (height / 2) / abs(dy) if dy else math.inf)
    return [centre[0] + dx * t, centre[1] + dy * t, 0]


def bullet_rows(items: list[str], size: int, width: int, dot: str = CORAL) -> VGroup:
    rows = [VGroup(Dot(color=dot, radius=0.09), label(t, size, width)).arrange(RIGHT, buff=0.3, aligned_edge=UP)
            for t in items]
    return VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.4)


def icon(name: str, height: float, color: str = FG):
    """A bundled Tabler icon drawn in one colour, or None when there is no such icon."""
    path = ICONS / f"{name}.svg"
    if name == "none" or not re.fullmatch(r"[a-z0-9-]+", name) or not path.is_file():
        return None
    svg_text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S).replace("currentColor", color)
    tmp = Path(tempfile.gettempdir()) / f"icon-{name}-{color.lstrip('#')}.svg"
    tmp.write_text(svg_text, encoding="utf-8")
    svg = SVGMobject(str(tmp))
    for part in svg.family_members_with_points():
        if part.get_stroke_width() > 0:
            part.set_stroke(color=color, width=4.5)
    return svg.scale_to_fit_height(height)


def tile(name: str, size: float, colour: str, number_text: str = ""):
    """A rounded coloured tile with an icon on it, like an app icon. With no icon it shows `number_text`, if given."""
    box = RoundedRectangle(corner_radius=size * 0.26, width=size, height=size, color=colour, fill_color=colour,
                           fill_opacity=1, stroke_width=0)
    ink = BG if colour == BLUE else FG
    glyph = icon(name, size * 0.58, ink)
    if glyph is None and number_text:
        glyph = Text(number_text, font_size=int(size * 42), color=ink, weight="BOLD", font=BODY_FONT)
    return VGroup(box, glyph.move_to(box)) if glyph is not None else VGroup(box)
