"""Manim scene that draws ONE validated scene spec. Run by `manim render`, never imported by the app.

Input comes from the JSON file named in SCENE_FILE: {"scene": {...}, "hold": seconds, "index": i, "total": n}.
The LLM never writes code; it only fills the spec, so layout and timing are fully controlled here.
"""
import json
import math
import os
import re
import tempfile
import textwrap
from pathlib import Path

from manim import (DOWN, LEFT, RIGHT, UL, UP, UR, Arrow, Circle, CurvedArrow, Dot, FadeIn, FadeOut, GrowArrow,
                   GrowFromEdge, LaggedStart, Line, MathTex, Polygon, RoundedRectangle, Scene, Sector,
                   Succession, SurroundingRectangle, SVGMobject, Text, VGroup, Write, Create)

# Brand colours of the web app (daylight white, blue-black ink and the four tile colours) so videos match it.
BG = "#fbfbf5"
FG = "#0d172f"
MUTED = "#535b6c"
YELLOW = "#ffdc3a"
CORAL = "#fd736d"
BLUE = "#245fd4"
MINT = "#6ce6ab"
TILES = [YELLOW, CORAL, MINT, BLUE]
FONT = "Noto Sans"  # pinned so output does not depend on the machine's default font
ICONS = Path(os.environ.get("ICON_DIR", Path(__file__).resolve().parents[1] / "assets" / "icons"))
AREA_W, AREA_H, AREA_Y = 11.6, 4.9, -0.55

SPEC = json.load(open(os.environ["SCENE_FILE"], encoding="utf-8"))


def clean(text: str) -> str:
    return "".join(ch for ch in text if ch.isprintable()).strip()


def label(text: str, size: int, width: int, color: str = FG, weight: str = "NORMAL") -> Text:
    return Text("\n".join(textwrap.wrap(clean(text), width)) or " ", font_size=size, color=color, weight=weight, font=FONT)


def fit(mob, max_w: float = AREA_W, max_h: float = AREA_H):
    if mob.width > max_w:
        mob.scale_to_fit_width(max_w)
    if mob.height > max_h:
        mob.scale_to_fit_height(max_h)
    return mob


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
        glyph = Text(number_text, font_size=int(size * 42), color=ink, weight="BOLD", font=FONT)
    return VGroup(box, glyph.move_to(box)) if glyph is not None else VGroup(box)


class Explainer(Scene):
    def construct(self):
        s, hold = SPEC["scene"], SPEC["hold"]
        self.camera.background_color = BG

        title = fit(label(s["heading"], 44, 38, FG, "BOLD"), 12.4, 1.3).to_edge(UP, buff=0.45)
        rule = Line(LEFT, RIGHT, color=BLUE, stroke_width=6).set_width(1.6).next_to(title, DOWN, buff=0.2)
        counter = Text(f"{SPEC['index'] + 1} / {SPEC['total']}", font_size=22, color=MUTED, font=FONT).to_corner(UR, buff=0.35)
        self.add(counter)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(rule), run_time=0.6)

        body = getattr(self, "draw_" + s["kind"])(s)
        everything = VGroup(title, rule, counter, *body)

        remaining = hold - 0.35 - self.time
        if remaining > 0.05:
            self.wait(remaining)
        self.play(FadeOut(everything), run_time=0.35)

    # ---- recap, process, formula, comparison -------------------------------------------------------------------

    def draw_bullets(self, s) -> list:
        rows = fit(bullet_rows(s["items"], 34, 52)).move_to([0, AREA_Y, 0])
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.3) for r in rows], lag_ratio=0.6,
                              run_time=0.8 + 0.5 * len(rows)))
        return [rows]

    def draw_flow(self, s) -> list:
        icons = s["icons"]
        boxes = []
        for i, t in enumerate(s["steps"]):
            txt = label(t, 28, 14)
            box = RoundedRectangle(corner_radius=0.2, width=max(txt.width + 0.7, 2.0), height=txt.height + 0.7,
                                   color=FG, fill_color=MINT, fill_opacity=1, stroke_width=3)
            group = VGroup(box, txt.move_to(box))
            if icons:
                group = VGroup(tile(icons[i], 0.9, TILES[i % 4], str(i + 1)), group).arrange(DOWN, buff=0.25)
            boxes.append(group)
        row = VGroup(*boxes).arrange(RIGHT, buff=1.0)
        arrows = [Arrow(a.get_right(), b.get_left(), buff=0.1, color=FG, stroke_width=4) for a, b in zip(row[:-1], row[1:])]
        scaled = fit(VGroup(row, *arrows)).move_to([0, AREA_Y + 0.4, 0])
        steps = []
        for i, b in enumerate(row):
            steps.append(FadeIn(b, shift=UP * 0.2, run_time=0.5))
            if i < len(arrows):
                steps.append(GrowArrow(arrows[i], run_time=0.4))
        self.play(Succession(*steps))
        return [scaled]

    def draw_equation(self, s) -> list:
        try:
            eq = MathTex(s["equation"], font_size=84, color=FG)
        except Exception:  # LaTeX failed to compile: show the source as plain text instead of crashing
            eq = Text(clean(s["equation"]), font_size=48, color=FG, font=FONT)
        fit(eq, AREA_W, 2.2).move_to([0, 0.5, 0])
        group = VGroup(eq)
        if s["captions"]:
            caption = VGroup(*[label(t, 30, 60, MUTED) for t in s["captions"]]).arrange(DOWN, buff=0.25)
            fit(caption, AREA_W, 1.8).next_to(eq, DOWN, buff=0.7)
            group.add(caption)
        self.play(Write(eq), run_time=1.5)
        if s["captions"]:
            self.play(FadeIn(group[1], shift=UP * 0.2), run_time=0.6)
        return [group]

    def draw_compare(self, s) -> list:
        cards = []
        sides = ((s["left_title"], s["left_items"], YELLOW), (s["right_title"], s["right_items"], CORAL))
        for title, items, fill in sides:
            content = VGroup(label(title, 34, 22, FG, "BOLD"), bullet_rows(items, 28, 24, FG)).arrange(
                DOWN, aligned_edge=LEFT, buff=0.4)
            fit(content, 5.0, 3.9)
            card = RoundedRectangle(corner_radius=0.3, width=5.6, height=4.5, color=fill, fill_color=fill,
                                    fill_opacity=1, stroke_width=0)
            content.move_to(card.get_corner(UL) + RIGHT * 0.5 + DOWN * 0.5, aligned_edge=UL)  # same start height in both cards
            cards.append(VGroup(card, content))
        both = VGroup(*cards).arrange(RIGHT, buff=0.6).move_to([0, AREA_Y + 0.1, 0])
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.25) for c in cards], lag_ratio=0.5, run_time=1.4))
        return [both]

    # ---- worked example ---------------------------------------------------------------------------------------

    def draw_steps(self, s) -> list:
        lines = []
        for src in s["lines"]:
            try:
                lines.append(MathTex(src, font_size=60, color=FG))
            except Exception:
                lines.append(Text(clean(src), font_size=40, color=FG, font=FONT))
        column = VGroup(*lines).arrange(DOWN, buff=0.5, aligned_edge=LEFT)
        notes = [label(n, 26, 28, MUTED) for n in s["notes"]]
        for line, note in zip(lines, notes):  # each note sits level with its line of working
            note.move_to([column.get_right()[0] + 0.7 + note.width / 2, line.get_center()[1], 0])
        whole = VGroup(column, *notes)
        fit(whole, AREA_W, AREA_H).move_to([0, AREA_Y + 0.2, 0])
        for i, line in enumerate(lines):
            self.play(Write(line), run_time=0.75)
            if notes:
                self.play(FadeIn(notes[i], shift=LEFT * 0.2), run_time=0.3)
        mark = SurroundingRectangle(lines[-1], color=CORAL, buff=0.18, corner_radius=0.15, stroke_width=5)
        self.play(Create(mark), run_time=0.5)
        return [whole, mark]
    # ---- maths pictures -----------------------------------------------------------------------------------------

    def draw_fractions(self, s) -> list:
        parsed = [tuple(int(x) for x in f.strip().split("/")) for f in s["fractions"]]
        shapes, parts = [], []
        if s["style"] == "bar":
            for k, (num, den) in enumerate(parsed):
                cells = VGroup(*[
                    RoundedRectangle(corner_radius=0.06, width=8.0 / den, height=1.1, color=FG, stroke_width=3,
                                     fill_color=TILES[k % 3] if i < num else BG, fill_opacity=1)
                    for i in range(den)]).arrange(RIGHT, buff=0)
                name = MathTex(rf"\frac{{{num}}}{{{den}}}", font_size=72, color=FG)
                row = VGroup(cells, name).arrange(RIGHT, buff=0.7)
                shapes.append(row)
                parts.append(cells)
            board = fit(VGroup(*shapes).arrange(DOWN, buff=0.55, aligned_edge=LEFT)).move_to([0, AREA_Y + 0.2, 0])
            self.play(LaggedStart(*[FadeIn(r, shift=UP * 0.2) for r in board], lag_ratio=0.4, run_time=0.9 + 0.4 * len(board)))
        else:
            for k, (num, den) in enumerate(parsed):
                sectors = VGroup(*[
                    Sector(radius=1.9 if len(parsed) == 1 else 1.65 if len(parsed) == 2 else 1.3, angle=math.tau / den, start_angle=math.pi / 2 - (i + 1) * math.tau / den,
                           color=FG, stroke_width=3, fill_color=TILES[k % 3] if i < num else BG, fill_opacity=1)
                    for i in range(den)])
                name = MathTex(rf"\frac{{{num}}}{{{den}}}", font_size=64, color=FG)
                shapes.append(VGroup(sectors, name).arrange(DOWN, buff=0.4))
            board = fit(VGroup(*shapes).arrange(RIGHT, buff=1.2)).move_to([0, AREA_Y + 0.2, 0])
            self.play(LaggedStart(*[FadeIn(r, shift=UP * 0.2) for r in board], lag_ratio=0.4, run_time=0.9 + 0.4 * len(board)))
        return [board]

    def draw_numberline(self, s) -> list:
        lo, hi, left, right = s["start"], s["end"], -5.4, 5.4
        y = AREA_Y + 0.3
        pos = lambda v: left + (v - lo) / (hi - lo) * (right - left)
        span = hi - lo
        step = next((st for st in (0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000) if span / st <= 12), span)
        ticks, marks, v = VGroup(), VGroup(), lo
        while v <= hi + 1e-9:
            ticks.add(Line([pos(v), y - 0.18, 0], [pos(v), y + 0.18, 0], color=FG, stroke_width=4))
            marks.add(Text(number(round(v, 6)), font_size=24, color=MUTED, font=FONT).move_to([pos(v), y - 0.6, 0]))
            v += step
        axis = Line([left - 0.3, y, 0], [right + 0.3, y, 0], color=FG, stroke_width=6)
        self.play(Create(axis), FadeIn(ticks), FadeIn(marks), run_time=1.0)
        shown = [axis, ticks, marks]
        for i, p in enumerate(s["points"]):
            dot = Dot([pos(p), y, 0], radius=0.2, color=TILES[i % 3])
            dot.set_stroke(FG, 3)
            text = s["labels"][i] if s["labels"] else number(p)
            tag = label(text, 30, 12, FG, "BOLD").next_to(dot, UP, buff=0.55)
            stem = Line(dot.get_top(), tag.get_bottom() + DOWN * 0.05, color=FG, stroke_width=3)
            self.play(FadeIn(dot, shift=DOWN * 0.3), Create(stem), FadeIn(tag), run_time=0.5)
            shown += [dot, stem, tag]
        return shown

    def draw_chart(self, s) -> list:
        n, top, vals = len(s["labels"]), 3.8, s["values"]
        peak = max(vals)
        base_y, left = AREA_Y - 1.7, -5.2
        axis_x = Line([left, base_y, 0], [5.8, base_y, 0], color=FG, stroke_width=5)
        axis_y = Line([left, base_y, 0], [left, base_y + top + 0.4, 0], color=FG, stroke_width=5)
        shown = [axis_x, axis_y]
        if s["unit"]:
            unit = label(s["unit"], 26, 22, MUTED).next_to(axis_y.get_top(), RIGHT, buff=0.25)
            shown.append(unit)
        slot = (5.8 - left - 0.4) / n
        pts, bars = [], []
        for i, (name, v) in enumerate(zip(s["labels"], vals)):
            h = max(0.05, v / peak * top)
            x = left + 0.2 + slot * (i + 0.5)
            if s["style"] == "bar":
                bar = RoundedRectangle(corner_radius=0.1, width=min(1.4, slot * 0.62), height=h, color=TILES[i % 4],
                                       fill_color=TILES[i % 4], fill_opacity=1, stroke_width=0).move_to([x, base_y + h / 2, 0])
                bars.append(bar)
            pts.append([x, base_y + h, 0])
            shown += [label(name, 24, 12, FG).move_to([x, base_y - 0.45, 0])]
        self.play(Create(axis_x), Create(axis_y), FadeIn(VGroup(*[m for m in shown[2:] if m is not None])), run_time=0.8)
        if s["style"] == "bar":
            self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.25, run_time=0.9 + 0.3 * n))
            values = [Text(number(v), font_size=28, color=FG, weight="BOLD", font=FONT).next_to(b, UP, buff=0.12)
                      for v, b in zip(vals, bars)]
            self.play(FadeIn(VGroup(*values)), run_time=0.4)
            return shown + bars + values
        segments = [Line(a, b, color=BLUE, stroke_width=7) for a, b in zip(pts[:-1], pts[1:])]
        dots = [Dot(p, radius=0.16, color=CORAL).set_stroke(FG, 3) for p in pts]
        values = [Text(number(v), font_size=28, color=FG, weight="BOLD", font=FONT).next_to(d, UP, buff=0.2)
                  for v, d in zip(vals, dots)]
        self.play(LaggedStart(*[Create(x) for x in segments], lag_ratio=0.5, run_time=1.0), FadeIn(VGroup(*dots)))
        self.play(FadeIn(VGroup(*values)), run_time=0.4)
        return shown + segments + dots + values

    def draw_shape(self, s) -> list:
        kind, labels = s["shape"], s["labels"]
        fill = dict(fill_color=YELLOW, fill_opacity=0.55, color=FG, stroke_width=6)
        cy = AREA_Y + 0.35
        if kind == "circle":
            body = Circle(radius=1.9, **fill).move_to([0, cy, 0])
            radius = Line(body.get_center(), body.get_right(), color=CORAL, stroke_width=7)
            tags = [label(labels[0], 30, 16, FG, "BOLD").next_to(radius.get_center(), UP, buff=0.22)]
            extra = [radius, Dot(body.get_center(), radius=0.1, color=FG)]
        elif kind == "rectangle":
            body = RoundedRectangle(corner_radius=0.08, width=5.2, height=3.0, **fill).move_to([0, cy, 0])
            tags = [label(labels[0], 30, 16, FG, "BOLD").next_to(body, DOWN, buff=0.2),
                    label(labels[1], 30, 16, FG, "BOLD").next_to(body, RIGHT, buff=0.3)]
            extra = []
        else:
            a, b = [-2.4, cy - 1.5, 0], [2.4, cy - 1.5, 0]
            c = [-2.4, cy + 1.6, 0] if kind == "right_triangle" else [0, cy + 1.6, 0]
            body = Polygon(a, b, c, **fill)
            mid = lambda p, q: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0]
            tags = [label(labels[0], 30, 16, FG, "BOLD").move_to(mid(a, b) + DOWN * 0.45),
                    label(labels[1], 30, 16, FG, "BOLD").move_to(mid(a, c) + LEFT * (0.5 + 0.12 * len(labels[1]))),
                    label(labels[2], 30, 16, FG, "BOLD").move_to(mid(b, c) + RIGHT * (0.5 + 0.12 * len(labels[2])) + UP * 0.1)]
            extra = []
            if kind == "right_triangle":
                m = 0.4
                extra = [Line([a[0] + m, a[1], 0], [a[0] + m, a[1] + m, 0], color=FG, stroke_width=4),
                         Line([a[0] + m, a[1] + m, 0], [a[0], a[1] + m, 0], color=FG, stroke_width=4)]
        shown = [body, *extra]
        self.play(Create(body), run_time=0.9)
        self.play(FadeIn(VGroup(*extra, *tags)), run_time=0.6)
        shown += tags
        if s["caption"]:
            caption = label(s["caption"], 32, 44, MUTED).move_to([0, cy - 2.65, 0])
            self.play(FadeIn(caption, shift=UP * 0.2), run_time=0.4)
            shown.append(caption)
        return shown

    # ---- science and general pictures -----------------------------------------------------------------------------

    def draw_forces(self, s) -> list:
        box = RoundedRectangle(corner_radius=0.25, width=3.0, height=1.8, color=FG, fill_color=MINT, fill_opacity=1,
                               stroke_width=4)
        name = label(s["object"], 30, 14, FG, "BOLD").move_to(box)
        vectors = {"left": LEFT, "right": RIGHT, "up": UP, "down": DOWN}
        arrows = []
        for f in s["forces"]:
            d = vectors[f["direction"]]
            length = (0.9 + 0.75 * f["size"]) if f["direction"] in ("left", "right") else (0.6 + 0.45 * f["size"])
            edge = box.get_edge_center(d)
            arrow = Arrow(edge, edge + d * length, buff=0.05, color=CORAL, stroke_width=9, max_tip_length_to_length_ratio=0.3)
            tag = label(f["label"], 28, 18, FG, "BOLD").next_to(arrow, d, buff=0.15)
            arrows.append((arrow, tag))
        everything = VGroup(box, name, *[m for pair in arrows for m in pair])
        fit(everything, AREA_W, AREA_H).move_to([0, AREA_Y + 0.15, 0])  # nothing may leave the picture area
        self.play(FadeIn(VGroup(box, name)), run_time=0.5)
        for arrow, tag in arrows:
            self.play(GrowArrow(arrow), FadeIn(tag), run_time=0.5)
        return [everything]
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
            labels.append(label(stage, 24, 14, FG, "BOLD").next_to(box, outward, buff=0.15))
            anchors.append(p)
        centre = label(s["center"], 30, 16, MUTED, "BOLD").move_to([cx, cy, 0])
        arrows = []
        for i in range(n):
            a, b = anchors[i], anchors[(i + 1) % n]
            va = [b[0] - a[0], b[1] - a[1]]
            norm = math.hypot(*va) or 1
            start = [a[0] + va[0] / norm * 0.85, a[1] + va[1] / norm * 0.85, 0]
            end = [b[0] - va[0] / norm * 0.85, b[1] - va[1] / norm * 0.85, 0]
            arrows.append(CurvedArrow(start, end, angle=-math.pi / 5, color=FG, stroke_width=5, tip_length=0.25))
        self.play(FadeIn(centre), run_time=0.3)
        for i in range(n):
            self.play(FadeIn(VGroup(tiles[i], labels[i]), scale=0.9), Create(arrows[i - 1]) if i > 0 else FadeIn(VGroup()), run_time=0.45)
        self.play(Create(arrows[n - 1]), run_time=0.45)
        return [centre, *tiles, *labels, *arrows]
    def draw_diagram(self, s) -> list:
        n, icons = len(s["parts"]), s["icons"]
        cx, cy, rx, ry = 0.0, AREA_Y + 0.05, 4.5 + 0.5 * max(0, n - 4), 2.1 + 0.15 * max(0, n - 4)
        hub = VGroup(tile(s["center_icon"], 1.5, YELLOW), label(s["center"], 28, 18, FG, "BOLD")).arrange(DOWN, buff=0.15)
        hub.move_to([cx, cy, 0])
        hub_box = RoundedRectangle(width=hub.width + 0.4, height=hub.height + 0.3, corner_radius=0.2).move_to(hub)
        pills, links = [], []
        for i, part in enumerate(s["parts"]):
            ang = math.pi / 2 - i * math.tau / n
            p = [cx + rx * math.cos(ang), cy + ry * math.sin(ang), 0]
            text = label(part, 26, 20, FG, "BOLD")
            pieces = [text]
            if icons and icons[i] != "none":
                pieces.insert(0, tile(icons[i], 0.8, TILES[(i + 1) % 4]))
            row = VGroup(*pieces).arrange(RIGHT, buff=0.25)
            pill = RoundedRectangle(corner_radius=0.3, width=row.width + 0.6, height=row.height + 0.35, color=FG,
                                    fill_color=BG, fill_opacity=1, stroke_width=3).move_to(p)
            row.move_to(pill)
            pills.append(VGroup(pill, row))
            links.append(Line(edge_point(hub.get_center(), hub_box.width, hub_box.height, p),
                              edge_point(p, pill.width, pill.height, hub.get_center()), color=MUTED, stroke_width=4))
        self.play(FadeIn(hub, scale=0.9), run_time=0.5)
        for link, pill in zip(links, pills):
            self.play(Create(link), FadeIn(pill, scale=0.92), run_time=0.4)
        return [hub, *links, *pills]
    def draw_timeline(self, s) -> list:
        n, y = len(s["events"]), AREA_Y + 0.1
        left, right = -5.6, 5.6
        axis = Line([left - 0.3, y, 0], [right + 0.3, y, 0], color=FG, stroke_width=6)
        self.play(Create(axis), run_time=0.6)
        shown = [axis]
        for i, event in enumerate(s["events"]):
            when, _, what = event.partition(":")
            if not what:
                when, what = "", event
            x = left + (right - left) * (i / (n - 1))
            dot = Dot([x, y, 0], radius=0.2, color=TILES[i % 4]).set_stroke(FG, 3)
            up = i % 2 == 0
            when_t = label(when, 30, 14, FG, "BOLD") if when.strip() else None
            what_t = label(what, 24, 18, FG)
            stack = VGroup(*[t for t in (when_t, what_t) if t is not None]).arrange(DOWN, buff=0.12)
            stack.next_to(dot, UP if up else DOWN, buff=0.4)
            if stack.get_right()[0] > 6.4:  # keep the text inside the frame at the ends of the line
                stack.shift(LEFT * (stack.get_right()[0] - 6.4))
            if stack.get_left()[0] < -6.4:
                stack.shift(RIGHT * (-6.4 - stack.get_left()[0]))
            stem_end = stack.get_edge_center(DOWN if up else UP)
            stem = Line(dot.get_center(), [dot.get_center()[0], stem_end[1], 0], color=MUTED, stroke_width=3)
            self.play(FadeIn(dot, scale=0.8), Create(stem), FadeIn(stack, shift=(DOWN if up else UP) * 0.2), run_time=0.45)
            shown += [dot, stem, stack]
        return shown
