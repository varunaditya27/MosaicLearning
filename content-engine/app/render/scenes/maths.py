"""Maths pictures: fractions, number lines, charts, shapes, graphs, solids, probability trees and tables."""

import math

from manim import (Axes, Circle, Create, DOWN, DashedLine, DashedVMobject, Dot, DoubleArrow, Ellipse, FadeIn, LEFT, Line, MathTex,
                   ParametricFunction, Polygon, RIGHT, RoundedRectangle, Sector, Text, UP, VGroup, Write)

from .kit import AREA_H, AREA_W, AREA_Y, BG, BLUE, BODY_FONT, CORAL, FG, MINT, MUTED, TILES, YELLOW, fit, heading, label, number, part, tag


class MathsScenes:
    """Maths pictures: fractions, number lines, charts, shapes, graphs, solids, probability trees and tables."""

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

    def draw_solid(self, s) -> list:
        kind, names = s["solid"], s["labels"]
        cx, cy = -2.0, AREA_Y + 0.25
        body, dims = getattr(self, "_solid_" + kind)(cx, cy, names)
        self.play(FadeIn(body), run_time=0.8)
        parts = [part(VGroup(*d), d[0]) for d in dims]
        if s["caption"]:
            parts.append(part(label(s["caption"], 36, 20, FG, "BOLD").move_to([3.9, cy, 0])))
        return parts

    def _dimension(self, start, end, text, side, gap=0.1, arrow=True):
        line = (DoubleArrow if arrow else Line)(start, end, buff=0, color=FG, stroke_width=5, **({"tip_length": 0.2} if arrow else {}))
        return line, tag(text, 30, 12).next_to(line, side, buff=gap)

    def _solid_box(self, cx, cy, names, w, h, dx, dy):
        x0, y0 = cx - w / 2 - dx / 2, cy - h / 2 - dy / 2
        a, b, c, d = [x0, y0, 0], [x0 + w, y0, 0], [x0 + w, y0 + h, 0], [x0, y0 + h, 0]
        back = lambda p: [p[0] + dx, p[1] + dy, 0]  # noqa: E731
        body = VGroup(Polygon(a, b, c, d, color=FG, stroke_width=5, fill_color=YELLOW, fill_opacity=0.6),
                      Polygon(d, c, back(c), back(d), color=FG, stroke_width=5, fill_color=MINT, fill_opacity=0.6),
                      Polygon(b, back(b), back(c), c, color=FG, stroke_width=5, fill_color=CORAL, fill_opacity=0.5))
        shift = lambda p, x, y: [p[0] + x, p[1] + y, 0]  # noqa: E731
        dims = [self._dimension(shift(a, 0, -0.4), shift(b, 0, -0.4), names[0], DOWN)]
        if len(names) == 3:
            dims.append(self._dimension(shift(b, 0.4, -0.2), shift(back(b), 0.4, -0.2), names[1], RIGHT))
            dims.append(self._dimension(shift(a, -0.45, 0), shift(d, -0.45, 0), names[2], LEFT))
        return body, dims

    def _solid_cube(self, cx, cy, names):
        return self._solid_box(cx, cy, names, 2.2, 2.2, 0.9, 0.65)

    def _solid_cuboid(self, cx, cy, names):
        return self._solid_box(cx, cy, names, 3.0, 2.0, 1.1, 0.75)

    def _solid_cylinder(self, cx, cy, names):
        rx, ry, h = 1.3, 0.4, 2.4
        top, bottom = cy + h / 2, cy - h / 2
        fill = dict(fill_color=YELLOW, fill_opacity=0.6)
        body = VGroup(Polygon([cx - rx, bottom, 0], [cx + rx, bottom, 0], [cx + rx, top, 0], [cx - rx, top, 0], stroke_width=0, **fill),
                      Ellipse(width=2 * rx, height=2 * ry, stroke_width=0, **fill).move_to([cx, bottom, 0]),
                      Line([cx - rx, bottom, 0], [cx - rx, top, 0], color=FG, stroke_width=5),
                      Line([cx + rx, bottom, 0], [cx + rx, top, 0], color=FG, stroke_width=5),
                      ParametricFunction(lambda t: [cx + rx * math.cos(t), bottom + ry * math.sin(t), 0], t_range=[math.pi, math.tau], color=FG, stroke_width=5),
                      Ellipse(width=2 * rx, height=2 * ry, color=FG, stroke_width=5, fill_color=MINT, fill_opacity=0.7).move_to([cx, top, 0]))
        radius = self._dimension([cx, top, 0], [cx + rx, top, 0], names[0], UP, 0.05, arrow=False)
        radius[0].set_color(CORAL)
        radius[1].move_to([cx + rx / 2, top + ry + 0.35, 0])
        height = self._dimension([cx + rx + 0.55, bottom, 0], [cx + rx + 0.55, top, 0], names[1], RIGHT)
        return body, [radius, height]

    def _solid_cone(self, cx, cy, names):
        rx, ry, h = 1.4, 0.4, 2.6
        apex, base = [cx, cy + h / 2, 0], [cx, cy - h / 2, 0]
        fill = dict(fill_color=YELLOW, fill_opacity=0.6)
        body = VGroup(Polygon([cx - rx, base[1], 0], [cx + rx, base[1], 0], apex, stroke_width=0, **fill),
                      Ellipse(width=2 * rx, height=2 * ry, stroke_width=0, **fill).move_to(base),
                      Line([cx - rx, base[1], 0], apex, color=FG, stroke_width=5), Line([cx + rx, base[1], 0], apex, color=FG, stroke_width=5),
                      ParametricFunction(lambda t: [cx + rx * math.cos(t), base[1] + ry * math.sin(t), 0], t_range=[math.pi, math.tau], color=FG, stroke_width=5))
        radius = self._dimension(base, [cx + rx, base[1], 0], names[0], DOWN, 0.1, arrow=False)
        radius[0].set_color(CORAL)
        radius[1].move_to([cx + rx / 2, base[1] - ry - 0.35, 0])
        height = (DashedLine(apex, base, color=FG, stroke_width=4), tag(names[1], 30, 12).move_to([cx - 1.9, cy, 0]))
        return body, [radius, height]

    def _solid_sphere(self, cx, cy, names):
        r = 1.5
        equator = lambda lo, hi: ParametricFunction(lambda t: [cx + r * math.cos(t), cy + 0.45 * math.sin(t), 0], t_range=[lo, hi], color=FG, stroke_width=4)  # noqa: E731
        body = VGroup(Circle(radius=r, color=FG, stroke_width=5, fill_color=YELLOW, fill_opacity=0.5).move_to([cx, cy, 0]),
                      equator(math.pi, math.tau), DashedVMobject(equator(0, math.pi), num_dashes=14), Dot([cx, cy, 0], radius=0.09, color=FG))
        radius = self._dimension([cx, cy, 0], [cx + r, cy, 0], names[0], UP, 0.05, arrow=False)
        radius[0].set_color(CORAL).set_stroke(width=7)
        radius[1].next_to([cx + r, cy, 0], RIGHT, buff=0.2)
        return body, [radius]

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
