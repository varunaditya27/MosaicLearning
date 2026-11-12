"""Manim scene that draws ONE validated scene spec. Run by `manim render`, never imported by the app.

Input comes from the JSON file named in SCENE_FILE: {"scene": {...}, "hold": seconds, "cues": [seconds, ...]}.
Each draw_<kind> draws what is fixed, then returns its parts in the order of cues.part_labels; each part is revealed
at its cue, which is the moment the narrator says it.
The LLM never writes code; it only fills the spec, so layout and timing are fully controlled here.
"""
import json
import math
import os
import re
import tempfile
import textwrap
from pathlib import Path

import manimpango

from manim import (DOWN, LEFT, ORIGIN, RIGHT, UL, UP, Arrow, Axes, Circle, CurvedArrow, Create, DashedLine, DoubleArrow,
                   Dot, Ellipse, FadeIn, FadeOut, Line, MathTex, MovingCameraScene, ParametricFunction, Polygon,
                   Restore, RoundedRectangle, Sector, SurroundingRectangle, SVGMobject, Text, Transform, VGroup, Write,
                   config, rate_functions)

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
FONTS = Path(os.environ.get("FONT_DIR", Path(__file__).resolve().parents[1] / "assets" / "fonts"))
ICONS = Path(os.environ.get("ICON_DIR", Path(__file__).resolve().parents[1] / "assets" / "icons"))
AREA_W, AREA_H, AREA_Y = 11.6, 4.9, -0.55
POP_SECONDS, LEAD, STAY_LIT, RELAX_SECONDS = 0.5, 0.2, 1.6, 0.4  # a part starts popping LEAD before its word
DIM = 0.45  # opacity of the parts already shown while a new one is highlighted
FOCUS_KINDS = {"diagram", "cycle", "flow", "timeline", "compare", "forces"}  # pictures spread wide enough for a camera move
FOCUS_ZOOM, FOCUS_PAN, FOCUS_MARGIN = 0.9, 0.2, 0.3  # share of the frame kept, share of the way to the part, spare room

SPEC = json.load(open(os.environ["SCENE_FILE"], encoding="utf-8"))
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


class Explainer(MovingCameraScene):
    def construct(self):
        s, hold = SPEC["scene"], SPEC["hold"]
        self.camera.background_color = BG
        self.finale = []  # animations played once every part is shown
        self.links = []  # (mobject, part, part): drawn once both of its parts are shown
        self.later = []  # functions run after everything is shown: they start motion that would fight the reveals

        title = fit(heading(s["heading"], 44, 38), 12.4, 1.3).to_edge(UP, buff=0.45)
        rule = Line(LEFT, RIGHT, color=BLUE, stroke_width=6).set_width(1.6).next_to(title, DOWN, buff=0.2)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(rule), run_time=0.6)

        self.reveal(getattr(self, "draw_" + s["kind"])(s), s["kind"])
        if self.finale:
            self.play(*self.finale, run_time=0.5)
        for start_motion in self.later:
            start_motion()

        remaining = hold - 0.35 - self.time
        if remaining > 0.05:
            self.wait(remaining)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.35)

    def reveal(self, parts: list, kind: str) -> None:
        """Show each part when it is spoken: it pops in inside a ring while the earlier parts dim.

        A long wait for the next word relaxes everything back to full brightness, and so does the end.
        """
        cues = SPEC["cues"]
        if len(parts) != len(cues):
            raise ValueError(f"{kind} drew {len(parts)} parts but there are {len(cues)} cues")
        zoom = kind in FOCUS_KINDS
        everything = VGroup(*self.mobjects, *[g for g, _ in parts], *[link[0] for link in self.links])
        lit: list = []
        ring = None
        shown: set[int] = set()
        faded: list = []  # parts currently dimmed
        pending = list(self.links)

        def relax():
            nonlocal ring
            if not lit:
                return
            animations = [Restore(p) for p in faded]
            faded.clear()
            if ring is not None:
                animations.append(FadeOut(ring))
            if zoom:
                animations.append(self.camera.frame.animate.move_to(ORIGIN).set(width=config.frame_width))
            self.play(*animations, run_time=RELAX_SECONDS)
            ring = None

        for i in sorted(range(len(parts)), key=lambda k: cues[k]):
            group, focus = parts[i]
            start = cues[i] - LEAD
            if lit and ring is not None and start - self.time > STAY_LIT + RELAX_SECONDS + 0.3:
                self.wait(STAY_LIT)
                relax()
            if start - self.time > 0.02:
                self.wait(start - self.time)
            targets = focus if isinstance(focus, list) else [focus]
            new_ring = VGroup(*[SurroundingRectangle(t, color=BLUE, buff=0.14, corner_radius=0.22, stroke_width=5) for t in targets])
            aim_at = VGroup(*targets)
            animations = [FadeIn(group, scale=0.8, rate_func=rate_functions.ease_out_back), Create(new_ring)]
            animations += [Transform(p, dimmed(p)) for p in lit if p is not group and p not in faded]
            faded += [p for p in lit if p is not group and p not in faded]
            shown.add(i)
            ready = [link for link in pending if link[1] in shown and link[2] in shown]
            pending = [link for link in pending if link not in ready]
            animations += [Create(link[0]) for link in ready]
            if ring is not None:
                animations.append(FadeOut(ring))
            if zoom:
                animations.append(self.look_at(everything, aim_at.get_center()))
            self.play(*animations, run_time=POP_SECONDS)
            for made in (group, *[link[0] for link in ready]):
                made.save_state()
                lit.append(made)
            ring = new_ring
        if lit and SPEC["hold"] - self.time - 0.35 > STAY_LIT + RELAX_SECONDS:
            self.wait(STAY_LIT)
        relax()

    def look_at(self, everything, target):
        """A camera move toward `target` that never cuts anything off: it zooms only as far as the picture leaves room."""
        full_w, full_h = config.frame_width, config.frame_height
        need_w, need_h = everything.width + 2 * FOCUS_MARGIN, everything.height + 2 * FOCUS_MARGIN
        zoom = min(1.0, max(FOCUS_ZOOM, need_w / full_w, need_h / full_h))
        half_w, half_h = full_w * zoom / 2, full_h * zoom / 2
        centre = []
        for axis, half, lo, hi in ((0, half_w, everything.get_left()[0], everything.get_right()[0]),
                                   (1, half_h, everything.get_bottom()[1], everything.get_top()[1])):
            low, high = hi + FOCUS_MARGIN - half, lo - FOCUS_MARGIN + half  # frame centres that keep both edges in view
            centre.append(min(max(target[axis] * FOCUS_PAN, low), high) if low <= high else 0.0)
        return self.camera.frame.animate.move_to([*centre, 0]).set(width=full_w * zoom)

    # ---- recap, process, formula, comparison -------------------------------------------------------------------

    def draw_bullets(self, s) -> list:
        rows = fit(bullet_rows(s["items"], 34, 52)).move_to([0, AREA_Y, 0])
        return [part(r) for r in rows]

    def draw_flow(self, s) -> list:
        icons = s["icons"]
        boxes = []
        for i, t in enumerate(s["steps"]):
            txt = tag(t, 28, 14, FG, "NORMAL")
            box = RoundedRectangle(corner_radius=0.2, width=max(txt.width + 0.7, 2.0), height=txt.height + 0.7,
                                   color=FG, fill_color=MINT, fill_opacity=1, stroke_width=3)
            group = VGroup(box, txt.move_to(box))
            if icons:
                group = VGroup(tile(icons[i], 0.9, TILES[i % 4], str(i + 1)), group).arrange(DOWN, buff=0.25)
            boxes.append(group)
        row = VGroup(*boxes).arrange(RIGHT, buff=1.0)
        arrows = [Arrow(a.get_right(), b.get_left(), buff=0.1, color=FG, stroke_width=4) for a, b in zip(row[:-1], row[1:])]
        fit(VGroup(row, *arrows)).move_to([0, AREA_Y + 0.4, 0])
        self.links = [(arrow, i, i + 1) for i, arrow in enumerate(arrows)]
        return [part(b) for b in row]

    def draw_equation(self, s) -> list:
        try:
            eq = MathTex(s["equation"], font_size=84, color=FG)
        except Exception:  # LaTeX failed to compile: show the source as plain text instead of crashing
            eq = Text(clean(s["equation"]), font_size=48, color=FG, font=BODY_FONT)
        fit(eq, AREA_W, 2.2).move_to([0, 0.5, 0])
        captions = []
        if s["captions"]:
            caption = VGroup(*[label(t, 30, 60, MUTED) for t in s["captions"]]).arrange(DOWN, buff=0.25)
            fit(caption, AREA_W, 1.8).next_to(eq, DOWN, buff=0.7)
            captions = [part(c) for c in caption]
        self.play(Write(eq), run_time=1.5)
        return captions

    def draw_compare(self, s) -> list:
        shells, parts = [], []
        sides = ((s["left_title"], s["left_items"], YELLOW), (s["right_title"], s["right_items"], CORAL))
        for title, items, fill in sides:
            head, rows = heading(title, 34, 22), bullet_rows(items, 28, 24, FG)
            content = VGroup(head, rows).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
            fit(content, 5.0, 3.9)
            card = RoundedRectangle(corner_radius=0.3, width=5.6, height=4.5, color=fill, fill_color=fill,
                                    fill_opacity=1, stroke_width=0)
            content.move_to(card.get_corner(UL) + RIGHT * 0.5 + DOWN * 0.5, aligned_edge=UL)  # same start height in both cards
            shells.append(VGroup(card, content))
            parts += [part(head), *[part(r) for r in rows]]
        VGroup(*shells).arrange(RIGHT, buff=0.6).move_to([0, AREA_Y + 0.1, 0])
        self.play(*[FadeIn(sh[0], shift=UP * 0.25) for sh in shells], run_time=0.8)
        return parts

    # ---- worked example ---------------------------------------------------------------------------------------

    def draw_steps(self, s) -> list:
        lines = []
        for src in s["lines"]:
            try:
                lines.append(MathTex(src, font_size=60, color=FG))
            except Exception:
                lines.append(Text(clean(src), font_size=40, color=FG, font=BODY_FONT))
        column = VGroup(*lines).arrange(DOWN, buff=0.5, aligned_edge=LEFT)
        notes = [label(n, 26, 28, MUTED) for n in s["notes"]]
        for line, note in zip(lines, notes):  # each note sits level with its line of working
            note.move_to([column.get_right()[0] + 0.7 + note.width / 2, line.get_center()[1], 0])
        fit(VGroup(column, *notes), AREA_W, AREA_H).move_to([0, AREA_Y + 0.2, 0])
        self.finale = [Create(SurroundingRectangle(lines[-1], color=CORAL, buff=0.18, corner_radius=0.15, stroke_width=5))]
        return [part(VGroup(line, notes[i]) if notes else line, line) for i, line in enumerate(lines)]

    # ---- maths pictures -----------------------------------------------------------------------------------------

    def draw_fractions(self, s) -> list:
        parsed = [tuple(int(x) for x in f.strip().split("/")) for f in s["fractions"]]
        shapes = []
        if s["style"] == "bar":
            for k, (num, den) in enumerate(parsed):
                cells = VGroup(*[
                    RoundedRectangle(corner_radius=0.06, width=8.0 / den, height=1.1, color=FG, stroke_width=3,
                                     fill_color=TILES[k % 3] if i < num else BG, fill_opacity=1)
                    for i in range(den)]).arrange(RIGHT, buff=0)
                name = MathTex(rf"\frac{{{num}}}{{{den}}}", font_size=72, color=FG)
                shapes.append(VGroup(cells, name).arrange(RIGHT, buff=0.7))
            board = fit(VGroup(*shapes).arrange(DOWN, buff=0.55, aligned_edge=LEFT)).move_to([0, AREA_Y + 0.2, 0])
        else:
            for k, (num, den) in enumerate(parsed):
                sectors = VGroup(*[
                    Sector(radius=1.9 if len(parsed) == 1 else 1.65 if len(parsed) == 2 else 1.3, angle=math.tau / den, start_angle=math.pi / 2 - (i + 1) * math.tau / den,
                           color=FG, stroke_width=3, fill_color=TILES[k % 3] if i < num else BG, fill_opacity=1)
                    for i in range(den)])
                name = MathTex(rf"\frac{{{num}}}{{{den}}}", font_size=64, color=FG)
                shapes.append(VGroup(sectors, name).arrange(DOWN, buff=0.4))
            board = fit(VGroup(*shapes).arrange(RIGHT, buff=1.2)).move_to([0, AREA_Y + 0.2, 0])
        return [part(r) for r in board]

    def draw_numberline(self, s) -> list:
        lo, hi, left, right = s["start"], s["end"], -5.4, 5.4
        y = AREA_Y + 0.3
        pos = lambda v: left + (v - lo) / (hi - lo) * (right - left)
        span = hi - lo
        step = next((st for st in (0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000) if span / st <= 12), span)
        ticks, marks, v = VGroup(), VGroup(), lo
        while v <= hi + 1e-9:
            ticks.add(Line([pos(v), y - 0.18, 0], [pos(v), y + 0.18, 0], color=FG, stroke_width=4))
            marks.add(Text(number(round(v, 6)), font_size=24, color=MUTED, font=BODY_FONT).move_to([pos(v), y - 0.6, 0]))
            v += step
        axis = Line([left - 0.3, y, 0], [right + 0.3, y, 0], color=FG, stroke_width=6)
        self.play(Create(axis), FadeIn(ticks), FadeIn(marks), run_time=1.0)
        parts = []
        for i, p in enumerate(s["points"]):
            dot = Dot([pos(p), y, 0], radius=0.2, color=TILES[i % 3])
            dot.set_stroke(FG, 3)
            text = s["labels"][i] if s["labels"] else number(p)
            name_tag = tag(text, 30, 12).next_to(dot, UP, buff=0.55)
            stem = Line(dot.get_top(), name_tag.get_bottom() + DOWN * 0.05, color=FG, stroke_width=3)
            parts.append(part(VGroup(dot, stem, name_tag)))
        return parts

    def draw_chart(self, s) -> list:
        n, top, vals = len(s["labels"]), 3.8, s["values"]
        peak = max(vals)
        base_y, left = AREA_Y - 1.7, -5.2
        axis_x = Line([left, base_y, 0], [5.8, base_y, 0], color=FG, stroke_width=5)
        axis_y = Line([left, base_y, 0], [left, base_y + top + 0.4, 0], color=FG, stroke_width=5)
        fixed = []
        if s["unit"]:
            fixed.append(label(s["unit"], 26, 22, MUTED).next_to(axis_y.get_top(), RIGHT, buff=0.25))
        slot = (5.8 - left - 0.4) / n
        pts, bars = [], []
        for i, (name, v) in enumerate(zip(s["labels"], vals)):
            h = max(0.05, v / peak * top)
            x = left + 0.2 + slot * (i + 0.5)
            if s["style"] == "bar":
                bars.append(RoundedRectangle(corner_radius=0.1, width=min(1.4, slot * 0.62), height=h, color=TILES[i % 4],
                                             fill_color=TILES[i % 4], fill_opacity=1, stroke_width=0).move_to([x, base_y + h / 2, 0]))
            pts.append([x, base_y + h, 0])
            fixed.append(tag(name, 24, 12).move_to([x, base_y - 0.45, 0]))
        self.play(Create(axis_x), Create(axis_y), FadeIn(VGroup(*fixed)), run_time=0.8)
        value = lambda v, anchor, gap: Text(number(v), font_size=28, color=FG, weight="BOLD", font=BODY_FONT).next_to(anchor, UP, buff=gap)
        if s["style"] == "bar":
            return [part(VGroup(b, value(v, b, 0.12))) for v, b in zip(vals, bars)]
        dots = [Dot(p, radius=0.16, color=CORAL).set_stroke(FG, 3) for p in pts]
        segments = [Line(a, b, color=BLUE, stroke_width=7) for a, b in zip(pts[:-1], pts[1:])]
        self.links = [(seg, i, i + 1) for i, seg in enumerate(segments)]
        return [part(VGroup(d, value(v, d, 0.2))) for v, d in zip(vals, dots)]

    def draw_shape(self, s) -> list:
        kind, labels = s["shape"], s["labels"]
        fill = dict(fill_color=YELLOW, fill_opacity=0.55, color=FG, stroke_width=6)
        cy = AREA_Y + 0.35
        if kind == "circle":
            body = Circle(radius=1.9, **fill).move_to([0, cy, 0])
            radius = Line(body.get_center(), body.get_right(), color=CORAL, stroke_width=7)
            tags = [tag(labels[0], 30, 16).next_to(radius.get_center(), UP, buff=0.22)]
            extra = [radius, Dot(body.get_center(), radius=0.1, color=FG)]
        elif kind == "rectangle":
            body = RoundedRectangle(corner_radius=0.08, width=5.2, height=3.0, **fill).move_to([0, cy, 0])
            tags = [tag(labels[0], 30, 16).next_to(body, DOWN, buff=0.2),
                    tag(labels[1], 30, 16).next_to(body, RIGHT, buff=0.3)]
            extra = []
        else:
            a, b = [-2.4, cy - 1.5, 0], [2.4, cy - 1.5, 0]
            c = [-2.4, cy + 1.6, 0] if kind == "right_triangle" else [0, cy + 1.6, 0]
            body = Polygon(a, b, c, **fill)
            mid = lambda p, q: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0]
            tags = [tag(labels[0], 30, 16).move_to(mid(a, b) + DOWN * 0.45),
                    tag(labels[1], 30, 16).move_to(mid(a, c) + LEFT * (0.5 + 0.12 * len(labels[1]))),
                    tag(labels[2], 30, 16).move_to(mid(b, c) + RIGHT * (0.5 + 0.12 * len(labels[2])) + UP * 0.1)]
            extra = []
            if kind == "right_triangle":
                m = 0.4
                extra = [Line([a[0] + m, a[1], 0], [a[0] + m, a[1] + m, 0], color=FG, stroke_width=4),
                         Line([a[0] + m, a[1] + m, 0], [a[0], a[1] + m, 0], color=FG, stroke_width=4)]
        self.play(Create(body), FadeIn(VGroup(*extra)), run_time=0.9)
        parts = [part(t) for t in tags]
        if s["caption"]:
            parts.append(part(label(s["caption"], 32, 44, MUTED).move_to([0, cy - 2.65, 0])))
        return parts

    # ---- science and general pictures -----------------------------------------------------------------------------

    def draw_forces(self, s) -> list:
        box = RoundedRectangle(corner_radius=0.25, width=3.0, height=1.8, color=FG, fill_color=MINT, fill_opacity=1,
                               stroke_width=4)
        name = tag(s["object"], 30, 14).move_to(box)
        vectors = {"left": LEFT, "right": RIGHT, "up": UP, "down": DOWN}
        arrows = []
        for f in s["forces"]:
            d = vectors[f["direction"]]
            length = (0.9 + 0.75 * f["size"]) if f["direction"] in ("left", "right") else (0.6 + 0.45 * f["size"])
            edge = box.get_edge_center(d)
            arrow = Arrow(edge, edge + d * length, buff=0.05, color=CORAL, stroke_width=9, max_tip_length_to_length_ratio=0.3)
            note = tag(f["label"], 28, 18).next_to(arrow, d, buff=0.15)
            arrows.append((arrow, note))
        fit(VGroup(box, name, *[m for pair in arrows for m in pair]), AREA_W, AREA_H).move_to([0, AREA_Y + 0.15, 0])  # nothing may leave the picture area
        self.play(FadeIn(VGroup(box, name)), run_time=0.5)
        return [part(VGroup(arrow, note), arrow) for arrow, note in arrows]

    def draw_cycle(self, s) -> list:
        n, icons = len(s["stages"]), s["icons"]
        cx, cy, rx, ry = 0.0, AREA_Y - 0.25, 3.9 + 0.2 * max(0, n - 4), 1.65 + 0.2 * max(0, n - 4)
        tiles, labels, anchors = [], [], []
        for i, stage in enumerate(s["stages"]):
            ang = math.pi / 2 - i * math.tau / n
            cos, sin = math.cos(ang), math.sin(ang)
            p = [cx + rx * cos, cy + ry * sin, 0]
            box = tile(icons[i] if icons else "none", 1.1, TILES[i % 4], str(i + 1)).move_to(p)
            outward = RIGHT if cos > 0.5 else LEFT if cos < -0.5 else (UP if sin > 0 else DOWN)
            tiles.append(box)
            labels.append(tag(stage, 24, 14).next_to(box, outward, buff=0.15))
            anchors.append(p)
        centre = tag(s["center"], 30, 16, MUTED).move_to([cx, cy, 0])
        arrows = []
        for i in range(n):
            a, b = anchors[i], anchors[(i + 1) % n]
            va = [b[0] - a[0], b[1] - a[1]]
            norm = math.hypot(*va) or 1
            start = [a[0] + va[0] / norm * 0.85, a[1] + va[1] / norm * 0.85, 0]
            end = [b[0] - va[0] / norm * 0.85, b[1] - va[1] / norm * 0.85, 0]
            arrows.append(CurvedArrow(start, end, angle=-math.pi / 5, color=FG, stroke_width=5, tip_length=0.25))
        self.play(FadeIn(centre), run_time=0.3)
        self.links = [(arrow, i, (i + 1) % n) for i, arrow in enumerate(arrows)]  # the last one closes the loop
        return [part(VGroup(tiles[i], labels[i]), tiles[i]) for i in range(n)]

    def draw_diagram(self, s) -> list:
        n, icons = len(s["parts"]), s["icons"]
        cx, cy, rx, ry = 0.0, AREA_Y + 0.05, 4.5 + 0.5 * max(0, n - 4), 2.1 + 0.15 * max(0, n - 4)
        hub = VGroup(tile(s["center_icon"], 1.5, YELLOW), tag(s["center"], 28, 18)).arrange(DOWN, buff=0.15)
        hub.move_to([cx, cy, 0])
        hub_box = RoundedRectangle(width=hub.width + 0.4, height=hub.height + 0.3, corner_radius=0.2).move_to(hub)
        parts = []
        for i, name in enumerate(s["parts"]):
            ang = math.pi / 2 - i * math.tau / n
            p = [cx + rx * math.cos(ang), cy + ry * math.sin(ang), 0]
            text = tag(name, 26, 20)
            pieces = [text]
            if icons and icons[i] != "none":
                pieces.insert(0, tile(icons[i], 0.8, TILES[(i + 1) % 4]))
            row = VGroup(*pieces).arrange(RIGHT, buff=0.25)
            pill = RoundedRectangle(corner_radius=0.3, width=row.width + 0.6, height=row.height + 0.35, color=FG,
                                    fill_color=BG, fill_opacity=1, stroke_width=3).move_to(p)
            row.move_to(pill)
            link = Line(edge_point(hub.get_center(), hub_box.width, hub_box.height, p),
                        edge_point(p, pill.width, pill.height, hub.get_center()), color=MUTED, stroke_width=4)
            parts.append(part(VGroup(link, pill, row), pill))
        self.play(FadeIn(hub, scale=0.9), run_time=0.5)
        return parts

    def draw_timeline(self, s) -> list:
        n, y = len(s["events"]), AREA_Y + 0.1
        left, right = -5.6, 5.6
        self.play(Create(Line([left - 0.3, y, 0], [right + 0.3, y, 0], color=FG, stroke_width=6)), run_time=0.6)
        parts = []
        for i, event in enumerate(s["events"]):
            when, _, what = event.partition(":")
            if not what:
                when, what = "", event
            x = left + (right - left) * (i / (n - 1))
            dot = Dot([x, y, 0], radius=0.2, color=TILES[i % 4]).set_stroke(FG, 3)
            up = i % 2 == 0
            when_t = heading(when, 28, 14) if when.strip() else None
            what_t = label(what, 24, 18, FG)
            stack = VGroup(*[t for t in (when_t, what_t) if t is not None]).arrange(DOWN, buff=0.12)
            stack.next_to(dot, UP if up else DOWN, buff=0.4)
            if stack.get_right()[0] > 6.4:  # keep the text inside the frame at the ends of the line
                stack.shift(LEFT * (stack.get_right()[0] - 6.4))
            if stack.get_left()[0] < -6.4:
                stack.shift(RIGHT * (-6.4 - stack.get_left()[0]))
            stem_end = stack.get_edge_center(DOWN if up else UP)
            stem = Line(dot.get_center(), [dot.get_center()[0], stem_end[1], 0], color=MUTED, stroke_width=3)
            parts.append(part(VGroup(dot, stem, stack), stack))
        return parts

    # ---- chemistry --------------------------------------------------------------------------------------------------

    def draw_reaction(self, s) -> list:
        def species(sp):
            coefficient, rest = re.match(r"^(\d*)(.*)$", sp["formula"]).groups()
            formula = MathTex(*([coefficient] if coefficient else []), rf"\mathrm{{{rest}}}", font_size=76, color=FG)
            if coefficient:
                formula[0].set_color(CORAL)
            return VGroup(formula, tag(sp["name"], 26, 14, MUTED)).arrange(DOWN, buff=0.3), formula

        reactants, products = [species(x) for x in s["reactants"]], [species(x) for x in s["products"]]
        plus = lambda: MathTex("+", font_size=64, color=FG)  # noqa: E731
        arrow = VGroup(Arrow(LEFT * 1.0, RIGHT * 1.0, buff=0, color=FG, stroke_width=7))
        if s["condition"]:
            arrow.add(tag(s["condition"], 28, 14, MUTED).next_to(arrow[0], UP, buff=0.15))
        row, between = [], []
        for side in (reactants, products):
            for i, (group, _) in enumerate(side):
                if i:
                    between.append(plus())
                    row.append(between[-1])
                row.append(group)
            if side is reactants:
                row.append(arrow)
        fit(VGroup(*row).arrange(RIGHT, buff=0.5), AREA_W, 3.4).move_to([0, AREA_Y + 0.4, 0])
        n_r = len(reactants)
        pluses = iter(between)
        self.links = [(next(pluses), i, i + 1) for i in range(n_r - 1)] + [(arrow, n_r - 1, n_r)]
        self.links += [(next(pluses), n_r + j, n_r + j + 1) for j in range(len(products) - 1)]
        return [part(g, f) for g, f in (*reactants, *products)]

    def draw_atom(self, s) -> list:
        counts = s["derived"]["shells"]
        centre = [2.0, AREA_Y + 0.25, 0]
        n, total = len(counts), s["protons"] + s["neutrons"]
        radii = [1.2 + 1.15 * i / (n - 1) for i in range(n)] if n > 1 else [1.5]
        dot_r = min(0.17, 0.62 / math.sqrt(total))
        nucleons, protons_left = VGroup(), s["protons"]
        for i in range(total):
            is_proton = protons_left > 0 and (i + 1) * s["protons"] / total >= s["protons"] - protons_left + 1
            protons_left -= is_proton
            ang, rad = i * 2.399963, dot_r * 1.75 * math.sqrt(i)
            nucleons.add(Dot([centre[0] + rad * math.cos(ang), centre[1] + rad * math.sin(ang), 0], radius=dot_r,
                             color=CORAL if is_proton else BLUE).set_stroke(FG, 1.5))
        card = VGroup(heading(s["symbol"], 96, 3), tag(s["name"], 40, 12),
                      VGroup(Dot(color=CORAL, radius=0.13), label(f'{s["protons"]} proton' + ("" if s["protons"] == 1 else "s"), 28, 14)).arrange(RIGHT, buff=0.2),
                      VGroup(Dot(color=BLUE, radius=0.13), label(f'{s["neutrons"]} neutron' + ("" if s["neutrons"] == 1 else "s"), 28, 14)).arrange(RIGHT, buff=0.2),
                      ).arrange(DOWN, aligned_edge=LEFT, buff=0.25).move_to([-4.2, AREA_Y + 0.25, 0])
        parts, rings = [part(VGroup(nucleons, card), nucleons)], []
        for i, (count, r) in enumerate(zip(counts, radii)):
            orbit = Circle(radius=r, color=MUTED, stroke_width=3).move_to(centre)
            start = 0.5 * i
            electrons = [Dot([centre[0] + r * math.cos(start + math.tau * k / count), centre[1] + r * math.sin(start + math.tau * k / count), 0],
                             radius=0.14, color=MINT).set_stroke(FG, 2.5) for k in range(count)]
            shell = VGroup(orbit, *electrons)
            rings.append((shell, 0.35 * (1 if i % 2 else -1) / (1 + 0.3 * i)))
            parts.append(part(shell, orbit))

        def spin():
            for shell, speed in rings:
                shell.add_updater(lambda m, dt, v=speed: m.rotate(dt * v, about_point=[centre[0], centre[1], 0]))
        self.later.append(spin)
        return parts

    def draw_molecule(self, s) -> list:
        d = s["derived"]
        scale, cy = 1.7, AREA_Y + 0.25
        radius = {"H": 0.46, "C": 0.68, "N": 0.62, "O": 0.62}
        fill = {"H": BG, "C": MUTED, "N": BLUE, "O": CORAL}
        ink = {"H": FG, "C": BG, "N": BG, "O": FG}
        centres = [[a["x"] * scale - 1.2, a["y"] * scale + cy, 0] for a in d["atoms"]]
        atoms = []
        for a, c in zip(d["atoms"], centres):
            ball = Circle(radius=radius[a["symbol"]], color=FG, stroke_width=4, fill_color=fill[a["symbol"]], fill_opacity=1)
            atoms.append(VGroup(ball, Text(a["symbol"], font_size=40, weight="BOLD", color=ink[a["symbol"]], font=BODY_FONT).move_to(ball)).move_to(c).set_z_index(2))
        links = []
        for i, j, order in d["bonds"]:
            a, b = centres[i], centres[j]
            length = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
            offsets = {1: [0], 2: [-0.09, 0.09], 3: [-0.15, 0, 0.15]}[order]
            lines = VGroup(*[Line([a[0] + nx * o, a[1] + ny * o, 0], [b[0] + nx * o, b[1] + ny * o, 0], color=FG, stroke_width=7)
                             for o in offsets]).set_z_index(1)
            links.append((lines, i, j))
        name = tag(s["molecule"].replace("_", " "), 38, 20, MUTED)
        formula = MathTex(rf"\mathrm{{{d['formula']}}}", font_size=72, color=FG)
        VGroup(name, formula).arrange(DOWN, buff=0.35).move_to([4.2, cy, 0])
        self.play(FadeIn(name), Write(formula), run_time=0.8)
        self.links = links
        return [part(a) for a in atoms]

    # ---- biology ----------------------------------------------------------------------------------------------------

    def draw_cell(self, s) -> list:
        plant = s["cell"] == "plant"
        cx, cy = 0.0, AREA_Y + 0.2
        at = lambda dx, dy: [cx + dx, cy + dy, 0]  # noqa: E731
        shapes, targets = {}, {}
        if plant:
            wall = RoundedRectangle(corner_radius=0.62, width=6.9, height=4.4, color=MUTED, stroke_width=14).move_to(at(0, 0))
            membrane = RoundedRectangle(corner_radius=0.5, width=6.5, height=4.0, color=FG, stroke_width=4,
                                        fill_color=MINT, fill_opacity=0.18).move_to(at(0, 0))
            base = VGroup(wall, membrane)
            shapes.update(cell_wall=wall, cell_membrane=membrane, cytoplasm=membrane)
            targets.update(cell_wall=at(-3.45, 1.2), cell_membrane=at(3.25, 1.0), cytoplasm=at(-0.2, -1.55))
        else:
            membrane = Ellipse(width=6.9, height=4.3, color=FG, stroke_width=5, fill_color=YELLOW, fill_opacity=0.28).move_to(at(0, 0))
            base = VGroup(membrane)
            shapes.update(cell_membrane=membrane, cytoplasm=membrane)
            targets.update(cell_membrane=at(3.2, 1.2), cytoplasm=at(0.3, -1.55))
        inside = VGroup()
        nucleus = VGroup(Circle(radius=0.8, color=FG, stroke_width=4, fill_color=BLUE, fill_opacity=0.5),
                         Circle(radius=0.25, color=FG, stroke_width=3, fill_color=BLUE, fill_opacity=0.9)).move_to(at(-1.5 if plant else -0.7, 0.45))
        mito = lambda x, y, tilt: VGroup(Ellipse(width=1.3, height=0.7, color=FG, stroke_width=4, fill_color=CORAL, fill_opacity=0.85),  # noqa: E731
                                          Ellipse(width=0.7, height=0.3, color=FG, stroke_width=3)).rotate(tilt).move_to(at(x, y))
        mitos = VGroup(*([mito(-0.3, -0.1, 1.5), mito(2.85, 0.1, 1.4)] if plant else [mito(1.9, -0.4, 0.4), mito(-2.2, -0.8, -0.3)]))
        inside.add(nucleus, mitos)
        farthest = lambda group: max(group, key=lambda m: abs(m.get_center()[0] - cx)).get_center()  # noqa: E731
        shapes.update(nucleus=nucleus, mitochondria=list(mitos))
        targets.update(nucleus=nucleus.get_center() + UP * 0.3, mitochondria=farthest(mitos))
        if plant:
            vacuole = RoundedRectangle(corner_radius=0.6, width=2.3, height=2.5, color=FG, stroke_width=4, fill_color=BLUE, fill_opacity=0.3).move_to(at(1.25, -0.1))
            chloro = VGroup(*[VGroup(Ellipse(width=0.95, height=0.55, color=FG, stroke_width=4, fill_color=MINT, fill_opacity=0.95),
                                     Line(LEFT * 0.28, RIGHT * 0.28, color=FG, stroke_width=3)).rotate(t).move_to(at(x, y))
                              for x, y, t in ((-2.45, -0.95, 0.3), (-0.75, -1.3, -0.2), (-2.3, 1.55, -0.3))])
            inside.add(vacuole, chloro)
            shapes.update(vacuole=vacuole, chloroplast=list(chloro))
            targets.update(vacuole=vacuole.get_center() + UP * 0.6, chloroplast=farthest(chloro))
        else:
            vacuole = VGroup(*[Circle(radius=0.28, color=FG, stroke_width=3, fill_color=BLUE, fill_opacity=0.3).move_to(at(x, y))
                               for x, y in ((1.4, 1.0), (-2.2, 0.95), (0.6, -0.6))])
            inside.add(vacuole)
            shapes["vacuole"] = list(vacuole)
            targets["vacuole"] = farthest(vacuole)
        self.play(Create(base), FadeIn(inside), run_time=1.0)
        sides = {-1: 0, 1: 0}
        slots = [1.5, 0.5, -0.5, -1.5]
        parts = []
        for name in s["labels"]:
            target = targets[name]
            side = 1 if target[0] >= cx else -1
            y = cy + slots[sides[side]]
            sides[side] += 1
            note = tag(name.replace("_", " "), 30, 14).move_to([cx + side * 5.1, y, 0])
            leader = Line(target, note.get_edge_center(-side * RIGHT) + (-side) * RIGHT * 0.1, color=FG, stroke_width=3)
            parts.append(part(VGroup(leader, Dot(target, radius=0.07, color=FG), note), shapes[name]))
        return parts

    def draw_punnett(self, s) -> list:
        p1, p2, kids = s["parent1"], s["parent2"], s["derived"]["offspring"]
        size, ox, oy = 1.9, -2.4, AREA_Y - 0.15
        colour = lambda g: YELLOW if g.isupper() else CORAL if g.islower() else MINT  # noqa: E731
        allele = lambda ch, x, y: label(ch, 60, 2, BLUE if ch.isupper() else CORAL, "BOLD").move_to([x, y, 0])  # noqa: E731
        grid, parts = VGroup(), []
        for i in range(2):
            for j in range(2):
                x, y = ox + (j - 0.5) * size, oy + (0.5 - i) * size
                grid.add(RoundedRectangle(corner_radius=0.12, width=size, height=size, color=FG, stroke_width=4, fill_color=BG, fill_opacity=1).move_to([x, y, 0]))
                box = RoundedRectangle(corner_radius=0.12, width=size - 0.14, height=size - 0.14, color=FG, stroke_width=3,
                                       fill_color=colour(kids[2 * i + j]), fill_opacity=1).move_to([x, y, 0])
                parts.append(part(VGroup(box, label(kids[2 * i + j], 64, 3, FG, "BOLD").move_to(box)), box))
        headers = VGroup(*[allele(p1[j], ox + (j - 0.5) * size, oy + size + 0.5) for j in range(2)],
                         *[allele(p2[i], ox - size - 0.35, oy + (0.5 - i) * size) for i in range(2)])
        cross = label(f"{p1} × {p2}", 64, 8, BLUE, "BOLD").move_to([3.7, oy + 0.9, 0])
        self.play(FadeIn(grid), FadeIn(headers), FadeIn(cross), run_time=0.8)
        if s["caption"]:
            parts.append(part(tag(s["caption"], 40, 22).move_to([3.7, oy - 0.5, 0])))
        return parts

    # ---- physics ----------------------------------------------------------------------------------------------------

    def draw_circuit(self, s) -> list:
        kind, names = s["circuit"], s["labels"]
        w, h, cy = 7.6, 3.2, AREA_Y + 0.15
        tl, tr, br, bl = [-w / 2, cy + h / 2, 0], [w / 2, cy + h / 2, 0], [w / 2, cy - h / 2, 0], [-w / 2, cy - h / 2, 0]
        branch_x = 0.9
        wires = VGroup(Polygon(tl, tr, br, bl, color=FG, stroke_width=7))
        if kind == "parallel":
            wires.add(Line([branch_x, cy + h / 2, 0], [branch_x, cy - h / 2, 0], color=FG, stroke_width=7))
        self.play(Create(wires), run_time=1.0)

        def bulb(x, y):
            glass = Circle(radius=0.46, color=FG, stroke_width=5, fill_color=YELLOW, fill_opacity=0.95)
            cross = VGroup(Line([-0.22, -0.22, 0], [0.22, 0.22, 0], color=FG, stroke_width=3), Line([-0.22, 0.22, 0], [0.22, -0.22, 0], color=FG, stroke_width=3))
            return VGroup(glass, cross).move_to([x, y, 0])

        cell = VGroup(RoundedRectangle(corner_radius=0.1, width=1.1, height=0.9, color=BG, fill_color=BG, fill_opacity=1, stroke_width=0),
                      Line([-0.45, 0.17, 0], [0.45, 0.17, 0], color=FG, stroke_width=6),
                      Line([-0.25, -0.17, 0], [0.25, -0.17, 0], color=FG, stroke_width=12)).move_to([-w / 2, cy, 0])
        if kind == "simple":
            bulbs, spots = [bulb(w / 2, cy)], [RIGHT]
        elif kind == "series":
            bulbs, spots = [bulb(-1.7, cy + h / 2), bulb(1.7, cy + h / 2)], [UP, UP]
        else:
            bulbs, spots = [bulb(branch_x, cy), bulb(w / 2, cy)], [LEFT, RIGHT]
        parts = [part(VGroup(cell, tag(names[0], 28, 16).next_to(cell, LEFT, buff=0.2)), cell)]
        for b, where, name in zip(bulbs, spots, names[1:]):
            parts.append(part(VGroup(b, tag(name, 28, 16).next_to(b, where, buff=0.25)), b))
        loops = [Polygon(tl, tr, br, bl)] if kind != "parallel" else [
            Polygon(tl, tr, br, bl), Polygon(tl, [branch_x, cy + h / 2, 0], [branch_x, cy - h / 2, 0], bl)]

        def flow():
            dots = VGroup(*[Dot(radius=0.1, color=CORAL).set_stroke(FG, 2) for _ in loops for _ in range(12)])
            clock = {"t": 0.0}

            def move(group, dt):
                clock["t"] += dt * 0.16
                for k, d in enumerate(group):
                    path, slot = loops[k // 12], k % 12
                    d.move_to(path.point_from_proportion((clock["t"] + slot / 12) % 1))
            move(dots, 0)
            self.play(FadeIn(dots), run_time=0.4)
            dots.add_updater(move)
        self.later.append(flow)
        return parts

    def draw_wave(self, s) -> list:
        kind, cy, amp, k, phase = s["wave"], AREA_Y + 0.35, 1.2, 1.1, 0.6
        wavelength = math.tau / k
        near = lambda offset, around: (offset + phase) / k + wavelength * round((around - (offset + phase) / k) / wavelength)  # noqa: E731
        baseline = DashedLine([-6.2, cy, 0], [6.2, cy, 0], color=MUTED, stroke_width=3)
        curve = lambda ph: ParametricFunction(lambda t: [t, cy + amp * math.sin(k * t - ph), 0], t_range=[-6.0, 6.0], color=BLUE, stroke_width=7)  # noqa: E731
        marks = {}
        if kind == "transverse":
            moving = curve(phase)
            self.play(FadeIn(baseline), Create(moving), run_time=1.2)
            x = near(math.pi / 2, -3.2)
            marks["crest"] = part(VGroup(Dot([x, cy + amp, 0], radius=0.14, color=CORAL).set_stroke(FG, 2.5), tag("Crest", 30, 10).move_to([x, cy + amp + 0.55, 0])))
            x = near(3 * math.pi / 2, 0.3)
            marks["trough"] = part(VGroup(Dot([x, cy - amp, 0], radius=0.14, color=CORAL).set_stroke(FG, 2.5), tag("Trough", 30, 10).move_to([x, cy - amp - 0.55, 0])))
            x = near(math.pi / 2, 3.3)
            arrow = DoubleArrow([x, cy, 0], [x, cy + amp, 0], buff=0, color=FG, stroke_width=5, tip_length=0.22)
            marks["amplitude"] = part(VGroup(arrow, tag("Amplitude", 30, 12).next_to(arrow, RIGHT, buff=0.15)), arrow)
            x1, low = near(math.pi / 2, -3.2), cy - amp - 1.05
            span = DoubleArrow([x1, low, 0], [x1 + wavelength, low, 0], buff=0, color=FG, stroke_width=5, tip_length=0.22)
            guides = VGroup(*[DashedLine([x, cy + amp, 0], [x, low, 0], color=MUTED, stroke_width=3) for x in (x1, x1 + wavelength)])
            marks["wavelength"] = part(VGroup(guides, span, tag("Wavelength", 30, 14).next_to(span, DOWN, buff=0.12)), span)
            shape_now = lambda ph: curve(ph)  # noqa: E731
        else:
            xs = [-5.6 + 0.25 * i for i in range(45)]
            shift = lambda x, ph: x + 0.3 * math.sin(k * x - ph)  # noqa: E731
            line_at = lambda x: Line([x, cy - 0.85, 0], [x, cy + 0.85, 0], color=BLUE, stroke_width=5)  # noqa: E731
            moving = VGroup(*[line_at(shift(x, phase)) for x in xs])
            self.play(FadeIn(baseline), Create(moving), run_time=1.2)
            comp = (math.pi + phase) / k
            xc = comp + wavelength * round((-2.6 - comp) / wavelength)
            rare = phase / k
            xr = rare + wavelength * round((0.3 - rare) / wavelength)
            span = DoubleArrow([xc, cy + 1.3, 0], [xc + wavelength, cy + 1.3, 0], buff=0, color=FG, stroke_width=5, tip_length=0.22)
            marks["compression"] = part(VGroup(Line([xc, cy - 1.05, 0], [xc, cy - 1.45, 0], color=FG, stroke_width=4), tag("Compression", 30, 14).move_to([xc, cy - 1.8, 0])))
            marks["rarefaction"] = part(VGroup(Line([xr, cy - 1.05, 0], [xr, cy - 1.45, 0], color=FG, stroke_width=4), tag("Rarefaction", 30, 14).move_to([xr, cy - 1.8, 0])))
            marks["wavelength"] = part(VGroup(span, tag("Wavelength", 30, 14).next_to(span, UP, buff=0.12)), span)
            shape_now = None
        shown = [marks[m] for m in s["marks"]]

        def travel():
            clock = {"t": phase}
            self.play(*[FadeOut(g) for g, _ in shown], run_time=0.4)
            if kind == "transverse":
                probe = Dot([0, cy + amp * math.sin(-phase), 0], radius=0.16, color=CORAL).set_stroke(FG, 2.5)
                self.play(FadeIn(probe), run_time=0.3)

                def update(m, dt):
                    clock["t"] += dt * 2.0
                    m.become(shape_now(clock["t"]))
                    probe.move_to([0, cy + amp * math.sin(-clock["t"]), 0])
                moving.add_updater(update)
            else:
                def update(m, dt):
                    clock["t"] += dt * 2.0
                    for x, line in zip(xs, m):
                        nx = shift(x, clock["t"])
                        line.put_start_and_end_on([nx, cy - 0.85, 0], [nx, cy + 0.85, 0])
                moving.add_updater(update)
        self.later.append(travel)
        return shown

    def draw_graph(self, s) -> list:
        d = s["derived"]
        lo, hi = d["x_range"][0], d["x_range"][1]
        places = lambda step: max(0, math.ceil(-math.log10(step) - 1e-9))  # noqa: E731
        numbers = lambda step: {"num_decimal_places": places(step), "color": FG}  # noqa: E731
        axes = Axes(x_range=d["x_range"], y_range=d["y_range"], x_length=8.6, y_length=4.3, tips=False,
                    axis_config={"color": FG, "stroke_width": 4, "include_numbers": True, "font_size": 26},
                    x_axis_config={"decimal_number_config": numbers(d["x_range"][2])},
                    y_axis_config={"decimal_number_config": numbers(d["y_range"][2])}).move_to([-0.6, AREA_Y + 0.05, 0])
        equation = MathTex(d["equation"], font_size=64, color=BLUE)
        equation.to_corner(UP + RIGHT, buff=0.55).shift(DOWN * 0.95)
        a, b, kind = s["a"], s["b"], s["graph"]
        f = {"line": lambda x: a * x + b, "parabola": lambda x: a * x * x + b,
             "sine": lambda x: a * math.sin(x) + b, "exponential": lambda x: a * 2 ** x + b}[kind]
        y_lo, y_hi = d["y_range"][0], d["y_range"][1]
        curve = axes.plot(f, x_range=[lo, hi], color=CORAL, stroke_width=7, use_smoothing=False)
        self.play(Create(axes), run_time=0.9)
        self.play(Write(equation), Create(curve), run_time=1.3)
        parts = []
        for pt in d["points"]:
            y = max(y_lo, min(y_hi, pt["y"]))
            spot = axes.c2p(pt["x"], y)
            dot = Dot(spot, radius=0.15, color=YELLOW).set_stroke(FG, 3)
            guides = VGroup(DashedLine(axes.c2p(pt["x"], 0), spot, color=MUTED, stroke_width=3), DashedLine(axes.c2p(0, y), spot, color=MUTED, stroke_width=3))
            text = tag(f"({pt['x']:g}, {pt['y']:g})", 30, 14).next_to(dot, UP + RIGHT, buff=0.1)
            parts.append(part(VGroup(guides, dot, text), dot))
        return parts
