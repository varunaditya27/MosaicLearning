"""Maths pictures: fractions, number lines, charts, graphs, probability trees and tables."""

import math

from manim import (Axes, Create, DOWN, DashedLine, Dot, FadeIn, LEFT, Line, MathTex, Polygon, RIGHT, RoundedRectangle, Sector,
                   Text, UP, VGroup, Write)

from .kit import AREA_H, AREA_W, AREA_Y, BG, BLUE, BODY_FONT, CORAL, FG, MUTED, TILES, YELLOW, fit, heading, label, number, part, tag


class MathsScenes:
    """Maths pictures: fractions, number lines, charts, graphs, probability trees and tables."""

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

    def draw_probability(self, s) -> list:
        paths, two = s["derived"]["paths"], bool(s["stage2"])
        cy, root = AREA_Y + 0.2, [-5.2, AREA_Y + 0.2, 0]
        n1, n2 = len(s["stage1"]), len(s["stage2"])
        leaf_gap = min(0.8, 4.4 / (n1 * max(1, n2)))
        node_gap = n2 * leaf_gap + 0.15 if two else 1.35
        nodes = [[-2.2, cy + ((n1 - 1) / 2 - i) * node_gap + (0 if two else 0), 0] for i in range(n1)]
        def chance(text, a, b):
            """The chance sits two thirds along its branch, on the outer side so neighbouring branches do not collide."""
            side = 1 if b[1] >= a[1] else -1
            return label(text, 26, 8, MUTED).move_to([a[0] + 0.62 * (b[0] - a[0]), a[1] + 0.62 * (b[1] - a[1]) + side * 0.27, 0])
        branch = lambda a, b: Line(a, b, color=FG, stroke_width=4)  # noqa: E731
        parts = []
        for i, o in enumerate(s["stage1"]):
            line = branch(root, nodes[i])
            pieces = [line, chance(o["chance"], root, nodes[i]), Dot(nodes[i], radius=0.11, color=CORAL).set_stroke(FG, 2.5)]
            if two:
                pieces.append(tag(o["name"], 30, 12).next_to(nodes[i], UP, buff=0.12))
            else:
                pieces.append(label(f'{o["name"]}  {paths[i]["chance"]}', 30, 24, FG, "BOLD").next_to(nodes[i], RIGHT, buff=0.3))
            parts.append(part(VGroup(*pieces), pieces[2]))
        self.play(FadeIn(Dot(root, radius=0.13, color=FG)), run_time=0.4)
        if two:
            for i, node in enumerate(nodes):
                for j, o in enumerate(s["stage2"]):
                    leaf = [1.4, node[1] + ((n2 - 1) / 2 - j) * leaf_gap, 0]
                    result = paths[i * n2 + j]
                    pieces = [branch(node, leaf), chance(o["chance"], node, leaf), Dot(leaf, radius=0.09, color=BLUE).set_stroke(FG, 2),
                              label(f'{", ".join(result["names"])}   {result["chance"]}', 28, 30, FG, "BOLD").next_to(leaf, RIGHT, buff=0.25)]
                    parts.append(part(VGroup(*pieces), pieces[3]))
        return parts

    def draw_table(self, s) -> list:
        columns, rows = s["columns"], s["rows"]
        head = [heading(c, 32, 16, BG) for c in columns]
        cells = [[label(c, 32, 22) for c in row] for row in rows]
        widths = [max(m.width for m in col) + 0.7 for col in zip(head, *cells)]
        height, left = 0.9, -sum(widths) / 2
        top = AREA_Y + 0.3 + (len(rows) + 1) * height / 2
        starts = [left + sum(widths[:k]) for k in range(len(widths))]

        def strip(r, texts, fill, opacity):
            box = VGroup(*[Polygon([x, top - r * height, 0], [x + w, top - r * height, 0], [x + w, top - (r + 1) * height, 0], [x, top - (r + 1) * height, 0],
                                   color=FG, stroke_width=3, fill_color=fill, fill_opacity=opacity) for x, w in zip(starts, widths)])
            for m, x, w in zip(texts, starts, widths):
                m.move_to([x + w / 2, top - (r + 0.5) * height, 0])
            return VGroup(box, *texts), box
        header, _ = strip(0, head, BLUE, 1)
        built = [strip(r + 1, cells[r], YELLOW if r % 2 == 0 else BG, 0.45 if r % 2 == 0 else 1) for r in range(len(rows))]
        fit(VGroup(header, *[b for b, _ in built]), AREA_W, AREA_H)
        self.play(FadeIn(header), run_time=0.6)
        return [part(group, box) for group, box in built]
