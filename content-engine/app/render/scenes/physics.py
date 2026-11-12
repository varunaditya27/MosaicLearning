"""Physics pictures: forces, circuits, waves, light rays and moving particles."""

import math
import random

from manim import (Arc, Arrow, Circle, Create, DOWN, DashedLine, Dot, DoubleArrow, Ellipse, FadeIn, FadeOut, LEFT, Line,
                   ParametricFunction, Polygon, RIGHT, RoundedRectangle, UP, VGroup)

from .kit import AREA_H, AREA_W, AREA_Y, BG, BLUE, CORAL, FG, MINT, MUTED, YELLOW, fit, part, tag


class PhysicsScenes:
    """Physics pictures: forces, circuits, waves, light rays and moving particles."""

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

    def draw_rays(self, s) -> list:
        cy = AREA_Y + 0.15
        if s["rays"] in ("reflection", "refraction"):
            marks = self._surface_rays(s, cy)
        else:
            marks = self._lens_rays(s, cy)
        return [marks[m] for m in s["marks"]]

    def _surface_rays(self, s, cy) -> dict:
        """Light meeting a mirror (reflection) or glass (refraction), with its angles from the normal."""
        kind, first, second = s["rays"], math.radians(s["angle"]), math.radians(s["derived"]["second"])
        o, reach, y0 = [0.0, cy - 0.2, 0], 3.3, cy - 0.2
        if kind == "reflection":
            surface = VGroup(Line([-4.4, y0, 0], [4.4, y0, 0], color=FG, stroke_width=8),
                             *[Line([x, y0, 0], [x - 0.3, y0 - 0.3, 0], color=FG, stroke_width=3) for x in [i * 0.55 - 4.2 for i in range(16)]])
            lower, out_sign, out_reach, out_start, out_text = 0.9, 1, reach, math.pi / 2, f'{s["derived"]["second"]}°'
        else:
            glass = Polygon([-4.6, y0, 0], [4.6, y0, 0], [4.6, y0 - 2.3, 0], [-4.6, y0 - 2.3, 0], color=BLUE, stroke_width=0, fill_color=BLUE, fill_opacity=0.18)
            surface = VGroup(glass, Line([-4.6, y0, 0], [4.6, y0, 0], color=FG, stroke_width=6),
                             tag("Air", 28, 6, MUTED).move_to([-4.0, y0 + 0.4, 0]), tag("Glass", 28, 6, MUTED).move_to([-4.0, y0 - 0.4, 0]))
            lower, out_sign, out_reach, out_start, out_text = 2.3, -1, 2.6, -math.pi / 2, f'{s["derived"]["second"]}°'
        self.play(FadeIn(surface), run_time=0.6)
        incident = Arrow([o[0] - reach * math.sin(first), o[1] + reach * math.cos(first), 0], o, buff=0, color=CORAL, stroke_width=7)
        leaves = [o[0] + out_reach * math.sin(second), o[1] + out_sign * out_reach * math.cos(second), 0]
        outgoing = Arrow(o, leaves, buff=0, color=CORAL if kind == "reflection" else BLUE, stroke_width=7)
        normal = DashedLine([0, y0 - lower, 0], [0, y0 + 2.6, 0], color=FG, stroke_width=4)
        arc = lambda start, angle: Arc(radius=1.0, start_angle=start, angle=angle, arc_center=o, color=FG, stroke_width=4)  # noqa: E731
        at = lambda mid: [o[0] + 1.5 * math.cos(mid), o[1] + 1.5 * math.sin(mid), 0]  # noqa: E731
        sign = 1 if kind == "reflection" else -1
        angle_in = VGroup(arc(math.pi / 2, first), tag(f'{s["angle"]}°', 30, 6).move_to(at(math.pi / 2 + first / 2)))
        angle_out = VGroup(arc(out_start, -second if kind == "reflection" else second),
                           tag(out_text, 30, 6).move_to(at(math.pi / 2 - second / 2 if kind == "reflection" else -math.pi / 2 + second / 2)))
        second_ray, second_angle = ("reflected ray", "angle of reflection") if kind == "reflection" else ("refracted ray", "angle of refraction")
        return {
            "incident ray": part(VGroup(incident, tag("incident ray", 28, 14).next_to(incident.get_start(), UP + LEFT, buff=0.05)), incident),
            second_ray: part(VGroup(outgoing, tag(second_ray, 28, 14).next_to(outgoing.get_end(), RIGHT if kind == "reflection" else DOWN, buff=0.1)), outgoing),
            "normal": part(VGroup(normal, tag("normal", 28, 8).next_to(normal.get_end(), UP, buff=0.1)), normal),
            "angle of incidence": part(angle_in, angle_in[0]),
            second_angle: part(angle_out, angle_out[0]),
        }

    def _lens_rays(self, s, cy) -> dict:
        """Parallel rays through a convex lens (they meet at the focus) or a concave lens (they spread out)."""
        convex, f = s["rays"] == "convex_lens", 2.6
        if convex:
            lens = Ellipse(width=0.7, height=3.6, color=FG, stroke_width=5, fill_color=BLUE, fill_opacity=0.25)
        else:
            edge = lambda y: 0.12 + 0.28 * (y / 1.8) ** 2  # noqa: E731
            ys = [1.8 - 3.6 * i / 24 for i in range(25)]
            lens = Polygon(*[[-edge(y), y, 0] for y in ys], *[[edge(y), y, 0] for y in reversed(ys)], color=FG, stroke_width=5, fill_color=BLUE, fill_opacity=0.25)
        lens.move_to([0, cy, 0])
        self.play(FadeIn(lens), run_time=0.6)
        axis = Line([-5.6, cy, 0], [5.6, cy, 0], color=MUTED, stroke_width=4)
        foci = VGroup(*[VGroup(Dot([x, cy, 0], radius=0.12, color=YELLOW).set_stroke(FG, 2.5), tag("F", 30, 2).move_to([x, cy - 0.5, 0])) for x in (-f, f)])
        heights = [-1.2, -0.6, 0.6, 1.2]
        incoming = VGroup(*[Arrow([-5.0, cy + y, 0], [0, cy + y, 0], buff=0, color=CORAL, stroke_width=6) for y in heights],
                          tag("parallel rays", 28, 14).move_to([-3.6, cy + 1.75, 0]))
        if convex:
            beyond = VGroup(*[Arrow([0, cy + y, 0], [1.7 * f, cy - 0.7 * y, 0], buff=0, color=BLUE, stroke_width=6) for y in heights],
                            tag("refracted rays", 28, 14).move_to([3.6, cy + 1.75, 0]))
            name = "refracted rays"
        else:
            beyond = VGroup(*[Arrow([0, cy + y, 0], [3.4, cy + 2.3 * y, 0], buff=0, color=BLUE, stroke_width=6) for y in heights],
                            *[DashedLine([-f, cy, 0], [0, cy + y, 0], color=MUTED, stroke_width=3) for y in heights],
                            tag("diverging rays", 28, 14).move_to([3.6, cy + 2.0, 0]))
            name = "diverging rays"
        return {"principal axis": part(VGroup(axis, tag("principal axis", 28, 14).move_to([5.6, cy + 0.4, 0])), axis),
                "focus": part(foci, [f[0] for f in foci]), "parallel rays": part(incoming, incoming[:-1]), name: part(beyond, beyond[:len(heights)])}

    def draw_particles(self, s) -> list:
        states, notes, rng = s["states"], s["notes"], random.Random(7)
        n = len(states)
        width, height, y = (3.5 if n == 3 else 4.3), 3.2, AREA_Y + 0.15
        colours, motion, parts = {"solid": CORAL, "liquid": BLUE, "gas": MINT}, [], []
        for i, state in enumerate(states):
            cx = (i - (n - 1) / 2) * (width + 0.55)
            frame = RoundedRectangle(corner_radius=0.2, width=width, height=height, color=FG, stroke_width=4, fill_color=BG, fill_opacity=1).move_to([cx, y, 0])
            if state == "solid":
                spots = [(cx + (c - 2.5) * 0.52, y - 0.95 + r * 0.52) for r in range(5) for c in range(6)]
            elif state == "liquid":
                spots = [(cx + (c - 3) * 0.48 + rng.uniform(-0.1, 0.1), y - 1.15 + r * 0.46 + rng.uniform(-0.08, 0.08)) for r in range(4) for c in range(7)]
            else:
                spots = [(cx + rng.uniform(-width / 2 + 0.3, width / 2 - 0.3), y + rng.uniform(-height / 2 + 0.3, height / 2 - 0.3)) for _ in range(9)]
            dots = VGroup(*[Dot([px, py, 0], radius=0.13, color=colours[state]).set_stroke(FG, 2) for px, py in spots])
            title = tag(state.capitalize(), 38, 10).next_to(frame, UP, buff=0.12)
            note = [tag(notes[i], 28, 22, MUTED).next_to(frame, DOWN, buff=0.12)] if notes and notes[i] else []
            parts.append(part(VGroup(frame, dots, title, *note), frame))
            motion.append((state, dots, [(px, py) for px, py in spots], (cx, y, width, height)))

        def jiggle():
            clock = {"t": 0.0}

            def move(_, dt):
                clock["t"] += dt
                t = clock["t"]
                for state, dots, base, (cx, cy, w, h) in motion:
                    for k, (dot, (bx, by)) in enumerate(zip(dots, base)):
                        if state == "gas":
                            dot.move_to([cx + (w / 2 - 0.3) * math.sin(0.9 * t + k * 1.7), cy + (h / 2 - 0.3) * math.sin(1.3 * t + k * 2.3), 0])
                        else:
                            amp = 0.05 if state == "solid" else 0.14
                            dot.move_to([bx + amp * math.sin(5 * t + k), by + amp * math.cos(4 * t + 1.3 * k), 0])
            holder = VGroup(*[d for _, dots, _, _ in motion for d in dots])
            holder.add_updater(move)
            self.add(holder)
        self.later.append(jiggle)
        return parts
