"""The scene engine: timing, reveals, highlights and camera."""

import json
import os

from manim import (Create, DOWN, FadeIn, FadeOut, LEFT, Line, MovingCameraScene, ORIGIN, RIGHT, Restore, SurroundingRectangle,
                   Transform, UP, VGroup, config, rate_functions)

from .presenter import Presenter, Timeline
from .kit import BG, BLUE, FOCUS_KINDS, FOCUS_MARGIN, FOCUS_PAN, FOCUS_ZOOM, LEAD, POP_SECONDS, RELAX_SECONDS, STAY_LIT, dimmed, fit, heading


PRESENTER_FRAME_WIDTH, PRESENTER_FRAME_CENTRE = 15.4, 1.5  # a wider frame leaves a strip on the right for the presenter; the lesson is drawn about 8% smaller


class EngineScene(MovingCameraScene):
    """Shows one scene: the title, the picture and, as the narrator speaks, each part of it."""

    def construct(self):
        spec = json.load(open(os.environ["SCENE_FILE"], encoding="utf-8"))
        self.spec = spec
        s, hold = spec["scene"], spec["hold"]
        self.camera.background_color = BG
        self.presenter = None
        if "presenter" in spec:
            self.camera.frame.set(width=PRESENTER_FRAME_WIDTH).move_to([PRESENTER_FRAME_CENTRE, 0, 0])
            talk = spec["presenter"]
            self.presenter = Presenter(Timeline(talk["words"], talk["speech_seconds"], spec["cues"]))
            self.presenter.attach(self)
        self.finale = []  # animations played once every part is shown
        self.links = []  # (mobject, part, part): drawn once both of its parts are shown
        self.later = []  # functions run after everything is shown: they start motion that would fight the reveals

        title = fit(heading(s["heading"], 44, 38), 12.4, 1.3).to_edge(UP, buff=0.45)
        rule = Line(LEFT, RIGHT, color=BLUE, stroke_width=6).set_width(1.6).next_to(title, DOWN, buff=0.2)
        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(rule), run_time=0.6)

        self.reveal(getattr(self, "draw_" + s["kind"])(s), s["kind"])
        if self.finale:
            self.play(*self.finale, run_time=0.5)
        for start_motion in self.later:
            start_motion()

        remaining = hold - 0.35 - self.time
        if remaining > 0.05:
            self.wait(remaining)
        self.play(*[FadeOut(m) for m in self.mobjects if self.presenter is None or m is not self.presenter.mobject], run_time=0.35)

    def reveal(self, parts: list, kind: str) -> None:
        """Show each part when it is spoken: it pops in inside a ring while the earlier parts dim.

        A long wait for the next word relaxes everything back to full brightness, and so does the end.
        """
        cues = self.spec["cues"]
        if len(parts) != len(cues):
            raise ValueError(f"{kind} drew {len(parts)} parts but there are {len(cues)} cues")
        zoom = kind in FOCUS_KINDS and self.presenter is None  # the camera stays put while the presenter stands in her strip
        everything = VGroup(*self.mobjects, *[g for g, _ in parts], *[link[0] for link in self.links])
        lit: list = []
        ring = None
        shown: set[int] = set()
        faded: list = []  # parts currently dimmed
        pending = list(self.links)

        def relax():
            nonlocal ring
            if not lit:
                return
            animations = [Restore(p) for p in faded]
            faded.clear()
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
            targets = focus if isinstance(focus, list) else [focus]
            new_ring = VGroup(*[SurroundingRectangle(t, color=BLUE, buff=0.14, corner_radius=0.22, stroke_width=5) for t in targets])
            aim_at = VGroup(*targets)
            animations = [FadeIn(group, scale=0.8, rate_func=rate_functions.ease_out_back), Create(new_ring)]
            animations += [Transform(p, dimmed(p)) for p in lit if p is not group and p not in faded]
            faded += [p for p in lit if p is not group and p not in faded]
            shown.add(i)
            ready = [link for link in pending if link[1] in shown and link[2] in shown]
            pending = [link for link in pending if link not in ready]
            animations += [Create(link[0]) for link in ready]
            if ring is not None:
                animations.append(FadeOut(ring))
            if zoom:
                animations.append(self.look_at(everything, aim_at.get_center()))
            self.play(*animations, run_time=POP_SECONDS)
            for made in (group, *[link[0] for link in ready]):
                made.save_state()
                lit.append(made)
            ring = new_ring
        if lit and self.spec["hold"] - self.time - 0.35 > STAY_LIT + RELAX_SECONDS:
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
