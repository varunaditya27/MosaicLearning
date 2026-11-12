"""Manim scene that draws ONE validated scene spec. Run by `manim render`, never imported by the app.

Input comes from the JSON file named in SCENE_FILE: {"scene": {...}, "hold": seconds, "index": i, "total": n}.
The LLM never writes code; it only fills the spec, so layout and timing are fully controlled here.
"""
import json
import os
import textwrap

from manim import (DOWN, LEFT, RIGHT, UL, UP, UR, Arrow, Dot, FadeIn, FadeOut, GrowArrow, LaggedStart,
                   Line, MathTex, RoundedRectangle, Scene, Succession, Text, VGroup, Write)

# Brand colours of the web app (daylight white, blue-black ink and the four tile colours) so videos match it.
BG = "#fbfbf5"
FG = "#0d172f"
MUTED = "#535b6c"
YELLOW = "#ffdc3a"
CORAL = "#fd736d"
BLUE = "#245fd4"
MINT = "#6ce6ab"
FONT = "Noto Sans"  # pinned so output does not depend on the machine's default font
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


def bullet_rows(items: list[str], size: int, width: int, dot: str = CORAL) -> VGroup:
    rows = [VGroup(Dot(color=dot, radius=0.09), label(t, size, width)).arrange(RIGHT, buff=0.3, aligned_edge=UP)
            for t in items]
    return VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.4)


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

    def draw_bullets(self, s) -> list:
        rows = fit(bullet_rows(s["items"], 34, 52)).move_to([0, AREA_Y, 0])
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.3) for r in rows], lag_ratio=0.6,
                              run_time=0.8 + 0.5 * len(rows)))
        return [rows]

    def draw_flow(self, s) -> list:
        boxes = []
        for t in s["items"]:
            txt = label(t, 28, 14)
            box = RoundedRectangle(corner_radius=0.2, width=max(txt.width + 0.7, 2.0), height=txt.height + 0.7,
                                   color=FG, fill_color=MINT, fill_opacity=1, stroke_width=3)
            boxes.append(VGroup(box, txt.move_to(box)))
        row = VGroup(*boxes).arrange(RIGHT, buff=1.0)
        arrows = [Arrow(a.get_right(), b.get_left(), buff=0.1, color=FG, stroke_width=4)
                  for a, b in zip(row[:-1], row[1:])]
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
            eq = MathTex(s["equation"], font_size=72, color=FG)
        except Exception:  # LaTeX failed to compile: show the source as plain text instead of crashing
            eq = Text(clean(s["equation"]), font_size=48, color=FG, font=FONT)
        fit(eq, AREA_W, 2.2).move_to([0, 0.5, 0])
        group = VGroup(eq)
        if s["items"]:
            caption = VGroup(*[label(t, 30, 60, MUTED) for t in s["items"]]).arrange(DOWN, buff=0.25)
            fit(caption, AREA_W, 1.8).next_to(eq, DOWN, buff=0.7)
            group.add(caption)
        self.play(Write(eq), run_time=1.5)
        if s["items"]:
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
