"""Biology pictures: cells, gene crosses and energy pyramids."""

from manim import (Circle, Create, Dot, Ellipse, FadeIn, LEFT, Line, Polygon, RIGHT, RoundedRectangle, UP, VGroup)

from .kit import AREA_Y, BG, BLUE, CORAL, FG, MINT, MUTED, TILES, YELLOW, fit, label, part, tag


# The seven cell parts in each narrated language. Written by the developer, not checked by a native speaker.
CELL_PARTS = {
    "hi": {"cell_membrane": "कोशिका झिल्ली", "cell_wall": "कोशिका भित्ति", "cytoplasm": "कोशिका द्रव्य", "nucleus": "केंद्रक",
           "mitochondria": "माइटोकॉन्ड्रिया", "chloroplast": "हरित लवक", "vacuole": "रसधानी"},
    "kn": {"cell_membrane": "ಕೋಶ ಪೊರೆ", "cell_wall": "ಕೋಶ ಭಿತ್ತಿ", "cytoplasm": "ಕೋಶದ್ರವ್ಯ", "nucleus": "ಕೇಂದ್ರಕ",
           "mitochondria": "ಮೈಟೊಕಾಂಡ್ರಿಯಾ", "chloroplast": "ಕ್ಲೋರೋಪ್ಲಾಸ್ಟ್", "vacuole": "ರಸಧಾನಿ"},
    "te": {"cell_membrane": "కణ త్వచం", "cell_wall": "కణ కవచం", "cytoplasm": "కణ ద్రవ్యం", "nucleus": "కేంద్రకం",
           "mitochondria": "మైటోకాండ్రియా", "chloroplast": "హరిత రేణువు", "vacuole": "రిక్తిక"},
    "ta": {"cell_membrane": "செல் சவ்வு", "cell_wall": "செல் சுவர்", "cytoplasm": "சைட்டோபிளாசம்", "nucleus": "உட்கரு",
           "mitochondria": "மைட்டோகாண்ட்ரியா", "chloroplast": "பசுங்கணிகம்", "vacuole": "வேக்குவோல்"},
}


class BiologyScenes:
    """Biology pictures: cells, gene crosses and energy pyramids."""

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
            names = CELL_PARTS.get(self.spec.get("language", "en"), {})
            # width 24 stops a name wrapping mid-word; fit keeps a long one off the cell
            note = fit(tag(names.get(name, name.replace("_", " ")), 30, 24), 3.1, 1.0).move_to([cx + side * 5.1, y, 0])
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

    def draw_pyramid(self, s) -> list:
        levels, amounts = s["levels"], s["amounts"]
        n, height, base_w, top_w = len(levels), 0.95, 8.6, 1.4
        bottom_y = AREA_Y + 0.25 - n * height / 2
        width = lambda k: base_w - (base_w - top_w) * k / n  # noqa: E731
        parts = []
        for i, name in enumerate(levels):
            wb, wt, y = width(i), width(i + 1), bottom_y + i * height
            layer = Polygon([-wb / 2 - 0.9, y, 0], [wb / 2 - 0.9, y, 0], [wt / 2 - 0.9, y + height, 0], [-wt / 2 - 0.9, y + height, 0],
                            color=FG, stroke_width=4, fill_color=TILES[i % 4], fill_opacity=0.9)
            text = fit(tag(name, 30, 22), (wb + wt) / 2 - 0.4, height * 0.8).move_to(layer)
            pieces = [layer, text]
            if amounts and amounts[i]:
                pieces.append(label(amounts[i], 40, 8, FG, "BOLD").move_to([base_w / 2 + 1.0, y + height / 2, 0]))
            parts.append(part(VGroup(*pieces), layer))
        return parts
