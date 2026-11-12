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

from manim import (DOWN, LEFT, ORIGIN, RIGHT, UL, UP, Arrow, Circle, CurvedArrow, Create, Dot, FadeIn, FadeOut, Line,
                   MathTex, MovingCameraScene, Polygon, Restore, RoundedRectangle, Sector, SurroundingRectangle,
                   SVGMobject, Text, VGroup, Write, config, rate_functions)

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
POP_SECONDS, LEAD, STAY_LIT, RELAX_SECONDS = 0.5, 0.2, 1.6, 0.4  # a part starts popping LEAD before its word
DIM = 0.45  # opacity of the parts already shown while a new one is highlighted
FOCUS_KINDS = {"diagram", "cycle", "flow", "timeline", "compare", "forces"}  # pictures spread wide enough for a camera move
FOCUS_ZOOM, FOCUS_PAN, FOCUS_MARGIN = 0.9, 0.2, 0.3  # share of the frame kept, share of the way to the part, spare room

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


def part(group, focus=None):
    """One revealable piece. The ring and camera aim at `focus` (default: the whole group)."""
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
        glyph = Text(number_text, font_size=int(size * 42), color=ink, weight="BOLD", font=FONT)
    return VGroup(box, glyph.move_to(box)) if glyph is not None else VGroup(box)


class Explainer(MovingCameraScene):
    def construct(self):
        s, hold = SPEC["scene"], SPEC["hold"]
        self.camera.background_color = BG
        self.finale = []  # animations played once every part is shown
        self.links = []  # (mobject, part, part): drawn once both of its parts are shown

        title = fit(label(s["heading"], 44, 38, FG, "BOLD"), 12.4, 1.3).to_edge(UP, buff=0.45)
        rule = Line(LEFT, RIGHT, color=BLUE, stroke_width=6).set_width(1.6).next_to(title, DOWN, buff=0.2)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(rule), run_time=0.6)

        self.reveal(getattr(self, "draw_" + s["kind"])(s), s["kind"])
        if self.finale:
            self.play(*self.finale, run_time=0.5)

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
        pending = list(self.links)

        def relax():
            nonlocal ring
            if not lit:
                return
            animations = [Restore(p) for p in lit]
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
            new_ring = SurroundingRectangle(focus, color=BLUE, buff=0.14, corner_radius=0.22, stroke_width=5)
            animations = [FadeIn(group, scale=0.8, rate_func=rate_functions.ease_out_back), Create(new_ring)]
            animations += [p.animate.set_opacity(DIM) for p in lit if p is not group]
            shown.add(i)
            ready = [link for link in pending if link[1] in shown and link[2] in shown]
            pending = [link for link in pending if link not in ready]
            animations += [Create(link[0]) for link in ready]
            if ring is not None:
                animations.append(FadeOut(ring))
            if zoom:
                animations.append(self.look_at(everything, focus.get_center()))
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
            txt = label(t, 28, 14)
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
            eq = Text(clean(s["equation"]), font_size=48, color=FG, font=FONT)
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
            heading, rows = label(title, 34, 22, FG, "BOLD"), bullet_rows(items, 28, 24, FG)
            content = VGroup(heading, rows).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
            fit(content, 5.0, 3.9)
            card = RoundedRectangle(corner_radius=0.3, width=5.6, height=4.5, color=fill, fill_color=fill,
                                    fill_opacity=1, stroke_width=0)
            content.move_to(card.get_corner(UL) + RIGHT * 0.5 + DOWN * 0.5, aligned_edge=UL)  # same start height in both cards
            shells.append(VGroup(card, content))
            parts += [part(heading), *[part(r) for r in rows]]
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
                lines.append(Text(clean(src), font_size=40, color=FG, font=FONT))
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
            marks.add(Text(number(round(v, 6)), font_size=24, color=MUTED, font=FONT).move_to([pos(v), y - 0.6, 0]))
            v += step
        axis = Line([left - 0.3, y, 0], [right + 0.3, y, 0], color=FG, stroke_width=6)
        self.play(Create(axis), FadeIn(ticks), FadeIn(marks), run_time=1.0)
        parts = []
        for i, p in enumerate(s["points"]):
            dot = Dot([pos(p), y, 0], radius=0.2, color=TILES[i % 3])
            dot.set_stroke(FG, 3)
            text = s["labels"][i] if s["labels"] else number(p)
            tag = label(text, 30, 12, FG, "BOLD").next_to(dot, UP, buff=0.55)
            stem = Line(dot.get_top(), tag.get_bottom() + DOWN * 0.05, color=FG, stroke_width=3)
            parts.append(part(VGroup(dot, stem, tag)))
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
            fixed.append(label(name, 24, 12, FG).move_to([x, base_y - 0.45, 0]))
        self.play(Create(axis_x), Create(axis_y), FadeIn(VGroup(*fixed)), run_time=0.8)
        value = lambda v, anchor, gap: Text(number(v), font_size=28, color=FG, weight="BOLD", font=FONT).next_to(anchor, UP, buff=gap)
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
        self.play(Create(body), FadeIn(VGroup(*extra)), run_time=0.9)
        parts = [part(t) for t in tags]
        if s["caption"]:
            parts.append(part(label(s["caption"], 32, 44, MUTED).move_to([0, cy - 2.65, 0])))
        return parts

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
        fit(VGroup(box, name, *[m for pair in arrows for m in pair]), AREA_W, AREA_H).move_to([0, AREA_Y + 0.15, 0])  # nothing may leave the picture area
        self.play(FadeIn(VGroup(box, name)), run_time=0.5)
        return [part(VGroup(arrow, tag), arrow) for arrow, tag in arrows]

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
        self.links = [(arrow, i, (i + 1) % n) for i, arrow in enumerate(arrows)]  # the last one closes the loop
        return [part(VGroup(tiles[i], labels[i]), tiles[i]) for i in range(n)]

    def draw_diagram(self, s) -> list:
        n, icons = len(s["parts"]), s["icons"]
        cx, cy, rx, ry = 0.0, AREA_Y + 0.05, 4.5 + 0.5 * max(0, n - 4), 2.1 + 0.15 * max(0, n - 4)
        hub = VGroup(tile(s["center_icon"], 1.5, YELLOW), label(s["center"], 28, 18, FG, "BOLD")).arrange(DOWN, buff=0.15)
        hub.move_to([cx, cy, 0])
        hub_box = RoundedRectangle(width=hub.width + 0.4, height=hub.height + 0.3, corner_radius=0.2).move_to(hub)
        parts = []
        for i, name in enumerate(s["parts"]):
            ang = math.pi / 2 - i * math.tau / n
            p = [cx + rx * math.cos(ang), cy + ry * math.sin(ang), 0]
            text = label(name, 26, 20, FG, "BOLD")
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
            parts.append(part(VGroup(dot, stem, stack), stack))
        return parts
