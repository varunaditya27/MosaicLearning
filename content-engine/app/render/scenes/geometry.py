"""Geometry pictures: shapes with measurements and solids with their dimensions."""

import math

from manim import (Circle, Create, DOWN, DashedLine, DashedVMobject, Dot, DoubleArrow, Ellipse, FadeIn, LEFT, Line,
                   ParametricFunction, Polygon, RIGHT, RoundedRectangle, UP, VGroup)

from .kit import AREA_Y, CORAL, FG, MINT, MUTED, YELLOW, label, part, tag


class GeometryScenes:
    """Geometry pictures: shapes with measurements and solids with their dimensions."""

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
