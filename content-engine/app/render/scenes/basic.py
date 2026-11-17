"""Explanatory layouts: lists, processes, formulas, comparisons, worked examples and diagrams."""

import math

from manim import (Arrow, Create, CurvedArrow, DOWN, Dot, FadeIn, LEFT, Line, MathTex, RIGHT, RoundedRectangle,
                   SurroundingRectangle, Text, UL, UP, VGroup, WHITE, Write)

from .kit import AREA_H, AREA_W, AREA_Y, BG, BLUE, BODY_FONT, CORAL, FG, MINT, MUTED, TILES, YELLOW, bullet_rows, clean, edge_point, fit, heading, label, part, tag, tile


class BasicScenes:
    """Explanatory layouts: lists, processes, formulas, comparisons, worked examples and diagrams."""

    def draw_bullets(self, s) -> list:
        """Each point is a card with a numbered tile, so a recap reads as a list of things to remember, not as loose text."""
        cards = []
        for i, text in enumerate(s["items"]):
            words = label(text, 36, 42)
            chip = tile("none", 0.72, TILES[i % 4], str(i + 1))
            height = max(1.05, words.height + 0.45)
            card = RoundedRectangle(corner_radius=0.3, width=10.4, height=height, fill_color=WHITE, fill_opacity=1, stroke_width=0)
            shadow = RoundedRectangle(corner_radius=0.3, width=10.4, height=height, fill_color=FG, fill_opacity=0.10,
                                      stroke_width=0).move_to(card).shift(DOWN * 0.09)
            chip.move_to(card.get_left() + RIGHT * 0.8)
            words.move_to(card.get_left() + RIGHT * 1.45 + words.width / 2 * RIGHT)
            cards.append(VGroup(shadow, card, chip, words))
        column = VGroup(*cards).arrange(DOWN, buff=0.24)
        fit(column).move_to([0, AREA_Y, 0])
        return [part(c) for c in cards]

    def draw_flow(self, s) -> list:
        icons = s["icons"]
        boxes = []
        for i, t in enumerate(s["steps"]):
            txt = tag(t, 36, 12, FG, "NORMAL")
            box = RoundedRectangle(corner_radius=0.28, width=max(txt.width + 0.9, 2.6), height=txt.height + 0.9,
                                   color=TILES[i % 4], fill_color=WHITE, fill_opacity=1, stroke_width=6)
            group = VGroup(box, txt.move_to(box))
            if icons:
                group = VGroup(tile(icons[i], 1.3, TILES[i % 4], str(i + 1)), group).arrange(DOWN, buff=0.3)
            boxes.append(group)
        row = VGroup(*boxes).arrange(RIGHT, buff=1.0)
        arrows = [Arrow(a.get_right(), b.get_left(), buff=0.1, color=BLUE, stroke_width=8, tip_length=0.3) for a, b in zip(row[:-1], row[1:])]
        fit(VGroup(row, *arrows)).move_to([0, AREA_Y + 0.4, 0])
        self.links = [(arrow, i, i + 1) for i, arrow in enumerate(arrows)]
        return [part(b) for b in row]

    def draw_equation(self, s) -> list:
        try:
            eq = MathTex(s["equation"], font_size=84, color=FG)
        except Exception:  # LaTeX failed to compile: show the source as plain text instead of crashing
            eq = Text(clean(s["equation"]), font_size=48, color=FG, font=BODY_FONT)
        fit(eq, AREA_W - 1.6, 2.2).move_to([0, 0.55, 0])
        card = RoundedRectangle(corner_radius=0.4, width=max(eq.width + 1.6, 5.0), height=eq.height + 1.3, fill_color=WHITE,
                                fill_opacity=1, stroke_width=0).move_to(eq)
        shadow = RoundedRectangle(corner_radius=0.4, width=card.width, height=card.height, fill_color=FG, fill_opacity=0.10,
                                  stroke_width=0).move_to(card).shift(DOWN * 0.1)
        captions = []
        if s["captions"]:
            caption = VGroup(*[label(t, 32, 60, FG) for t in s["captions"]]).arrange(DOWN, buff=0.25)
            fit(caption, AREA_W, 1.6).next_to(card, DOWN, buff=0.5)
            captions = [part(c) for c in caption]
        self.play(FadeIn(VGroup(shadow, card), shift=UP * 0.2), run_time=0.4)
        self.play(Write(eq), run_time=1.3)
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
