"""Chemistry pictures: reactions, atoms and molecules."""

import math
import re

from manim import (Arrow, Circle, DOWN, Dot, FadeIn, LEFT, Line, MathTex, RIGHT, Text, UP, VGroup, Write)

from .kit import AREA_W, AREA_Y, BG, BLUE, BODY_FONT, CORAL, FG, MINT, MUTED, fit, heading, label, part, tag


class ChemistryScenes:
    """Chemistry pictures: reactions, atoms and molecules."""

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
