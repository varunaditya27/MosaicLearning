"""Ari drawn with Manim shapes, from the same geometry as the web version (frontend/components/companion/characters/ari).

Coordinates below are the web drawing's, 280 wide and 340 tall with y pointing down; `Space` maps them into the scene.
Every moving part is a `Joint`: a group plus an invisible marker at the place it turns about, so a part that is carried
along by its parent still turns about the right point.
"""
from __future__ import annotations

import math
import re

import numpy as np
from manim import (CapStyleType, Circle, DEGREES, DOWN, Dot, LineJointType, RoundedRectangle, VGroup, VMobject)

from .timeline import Moment, Timeline

SKIN, SKIN_EDGE, HAIR, GOLD, GOLD_EDGE = "#c98a5b", "#a86d43", "#1c2559", "#ffd34a", "#c99a10"
INK, PAPER, TROUSERS, SHOES, SHOES_EDGE, BAG, BAG_EDGE = "#0d172f", "#fbfbf5", "#233067", "#6b4a35", "#4a3224", "#d9a441", "#a67a22"
TILE = {"read": ("#ffdc3a", "#d2a400"), "practice": ("#fd736d", "#cc3d3d"), "present": ("#245fd4", "#033ba6"), "watch": ("#6de6ae", "#1fa96e")}
SCARF = ("read", "practice", "present", "watch")

MOUTH = {
    "closed": "M-11 0 Q0 -1 11 0 Q0 4 -11 0 Z",
    "smile": "M-14 -2 Q0 12 14 -2 Q0 5 -14 -2 Z",
    "small": "M-9 -3 Q0 18 9 -3 Q0 1 -9 -3 Z",
    "wide": "M-17 -5 Q0 28 17 -5 Q0 0 -17 -5 Z",
    "oo": "M-6 4 Q0 -4 6 4 Q0 12 -6 4 Z",
    "teeth": "M-15 -4 Q0 9 15 -4 L12 5 Q0 14 -12 5 Z",
    "round": "M-8 4 Q0 -6 8 4 Q0 14 -8 4 Z",
}
HAIR_BACK = "M100 118 C92 60 132 40 162 44 C196 40 230 66 220 120 C218 138 212 150 206 156 L114 156 C108 150 102 136 100 118 Z"
HAIR_FRONT = "M108 108 C104 66 138 50 166 54 C196 52 222 78 214 108 C204 90 194 84 180 84 C170 98 142 96 130 84 C118 90 110 98 108 108 Z"
TUFT = "M150 48 C142 22 176 14 184 34 C172 32 164 40 168 52 Z"
HEADBAND = "M146 62 C164 56 188 62 198 80"
THREAD = "M84 146 C76 126 66 108 62 70 C63.4 68.9 67.3 65.4 70.2 63.7 C73.1 62.0 76.3 60.8 79.3 60.0 C82.3 59.2 85.4 59.0 88.1 59.2 C90.8 59.3 93.4 60.1 95.5 61.0 C97.5 62.0 99.2 63.5 100.3 65.0 C101.4 66.5 102.0 68.3 102.0 70.0 C102.0 71.7 101.4 73.5 100.3 75.0 C99.2 76.5 97.5 78.0 95.5 79.0 C93.4 79.9 90.8 80.7 88.1 80.8 C85.4 81.0 82.3 80.8 79.3 80.0 C76.3 79.2 73.1 78.0 70.2 76.3 C67.3 74.6 64.4 72.4 62.0 70.0 C59.6 67.6 57.4 64.7 55.7 61.8 C54.0 58.9 52.8 55.7 52.0 52.7 C51.2 49.7 51.0 46.6 51.2 43.9 C51.3 41.2 52.1 38.6 53.0 36.5 C54.0 34.5 55.5 32.8 57.0 31.7 C58.5 30.6 60.3 30.0 62.0 30.0 C63.7 30.0 65.5 30.6 67.0 31.7 C68.5 32.8 70.0 34.5 71.0 36.5 C71.9 38.6 72.7 41.2 72.8 43.9 C73.0 46.6 72.8 49.7 72.0 52.7 C71.2 55.7 70.0 58.9 68.3 61.8 C66.6 64.7 64.4 67.6 62.0 70.0 C59.6 72.4 56.7 74.6 53.8 76.3 C50.9 78.0 47.7 79.2 44.7 80.0 C41.7 80.8 38.6 81.0 35.9 80.8 C33.2 80.7 30.6 79.9 28.5 79.0 C26.5 78.0 24.8 76.5 23.7 75.0 C22.6 73.5 22.0 71.7 22.0 70.0 C22.0 68.3 22.6 66.5 23.7 65.0 C24.8 63.5 26.5 62.0 28.5 61.0 C30.6 60.1 33.2 59.3 35.9 59.2 C38.6 59.0 41.7 59.2 44.7 60.0 C47.7 60.8 50.9 62.0 53.8 63.7 C56.7 65.4 59.6 67.6 62.0 70.0 C64.4 72.4 66.6 75.3 68.3 78.2 C70.0 81.1 71.2 84.3 72.0 87.3 C72.8 90.3 73.0 93.4 72.8 96.1 C72.7 98.8 71.9 101.4 71.0 103.5 C70.0 105.5 68.5 107.2 67.0 108.3 C65.5 109.4 63.7 110.0 62.0 110.0 C60.3 110.0 58.5 109.4 57.0 108.3 C55.5 107.2 54.0 105.5 53.0 103.5 C52.1 101.4 51.3 98.8 51.2 96.1 C51.0 93.4 51.2 90.3 52.0 87.3 C52.8 84.3 54.0 81.1 55.7 78.2 C57.4 75.3 60.9 71.4 62.0 70.0"
TAIL = ((204, 164, 16), (224, 178, 34), (236, 202, 52), (240, 228, 70))
STROKE_UNIT = 0.01  # one unit of Manim stroke width is this many scene units


class Space:
    """Maps the web drawing into the scene: `scale` scene units per drawing unit, feet on `feet_y`, centred on `centre_x`."""

    def __init__(self, scale: float, centre_x: float, feet_y: float) -> None:
        self.scale, self.centre_x, self.feet_y = scale, centre_x, feet_y

    def pt(self, x: float, y: float) -> np.ndarray:
        return np.array([self.centre_x + (x - 148.5) * self.scale, self.feet_y + (322 - y) * self.scale, 0.0])

    def width(self, drawing_units: float) -> float:
        return drawing_units * self.scale / STROKE_UNIT


class Joint:
    """A group that turns about a marker. `angle` is in the web drawing's sense: degrees, clockwise."""

    def __init__(self, parts: list, at: np.ndarray) -> None:
        self.marker = Dot(at, radius=0.001, fill_opacity=0, stroke_width=0)
        self.group = VGroup(*parts, self.marker)
        self.angle = 0.0

    def turn(self, angle: float) -> None:
        if abs(angle - self.angle) > 1e-3:
            self.group.rotate(-(angle - self.angle) * DEGREES, about_point=self.marker.get_center())
            self.angle = angle


def _solid(mob, fill: str):
    mob.set_fill(fill, opacity=1)
    mob.set_stroke(width=0)
    return mob


def _path(space: Space, d: str, origin: tuple[float, float] = (0, 0)) -> VMobject:
    """A closed or open outline from the few SVG path commands the drawing uses (M L l C Q Z)."""
    tokens = re.findall(r"[MLlCQZ]|-?\d+\.?\d*", d)
    mob, here, i, cmd = VMobject(), np.zeros(3), 0, ""

    def point(x, y):
        return space.pt(float(x) + origin[0], float(y) + origin[1])

    while i < len(tokens):
        if tokens[i] in "MLlCQZ":
            cmd = tokens[i]
            i += 1
            if cmd == "Z":
                mob.close_path()
                continue
        if cmd == "M":
            here = point(tokens[i], tokens[i + 1])
            mob.start_new_path(here)
            i += 2
            cmd = "L"
        elif cmd == "L":
            here = point(tokens[i], tokens[i + 1])
            mob.add_line_to(here)
            i += 2
        elif cmd == "l":
            here = here + np.array([float(tokens[i]), -float(tokens[i + 1]), 0.0]) * space.scale
            mob.add_line_to(here)
            i += 2
        elif cmd == "C":
            h1, h2, end = (point(tokens[i + k], tokens[i + k + 1]) for k in (0, 2, 4))
            mob.add_cubic_bezier_curve_to(h1, h2, end)
            here = end
            i += 6
        elif cmd == "Q":
            c, end = point(tokens[i], tokens[i + 1]), point(tokens[i + 2], tokens[i + 3])
            mob.add_cubic_bezier_curve_to(here + 2 / 3 * (c - here), end + 2 / 3 * (c - end), end)
            here = end
            i += 4
    return mob


class Ari:
    """The presenter. `mobject` goes into the scene; the scene calls `update(t)` every frame with its own clock."""

    def __init__(self, timeline: Timeline, scale: float = 0.009, centre_x: float = 7.6, feet_y: float = -4.18) -> None:
        self.timeline = timeline
        self.space = sp = Space(scale, centre_x, feet_y)
        self._build(sp)
        self._shown = "smile"
        self._pupil = np.zeros(3)
        self._lift = {"upper": 0.0, "head": 0.0, "thread": 0.0}

    # --- drawing -----------------------------------------------------------------------------------------------------

    def _block(self, x, y, w, h, r, fill, edge, lift=6):
        sp = self.space
        shape = lambda yy, colour: _solid(RoundedRectangle(corner_radius=r * sp.scale, width=w * sp.scale, height=h * sp.scale).move_to(sp.pt(x + w / 2, yy + h / 2)), colour)  # noqa: E731
        return VGroup(shape(y + lift, edge), shape(y, fill))

    def _disc(self, cx, cy, r, colour):
        return _solid(Circle(radius=r * self.space.scale).move_to(self.space.pt(cx, cy)), colour)

    def _line(self, d, colour, width):
        mob = _path(self.space, d)
        mob.set_fill(opacity=0)
        mob.set_stroke(colour, width=self.space.width(width))
        mob.cap_style, mob.joint_type = CapStyleType.ROUND, LineJointType.ROUND
        return mob

    def _arm(self, shoulder_x: float, thumb: int):
        sp, y = self.space, 186
        sleeve = TILE["present"]
        upper = VGroup(
            _solid(RoundedRectangle(corner_radius=9 * sp.scale, width=18 * sp.scale, height=30 * sp.scale).move_to(sp.pt(shoulder_x, y + 20)), SKIN_EDGE),
            _solid(RoundedRectangle(corner_radius=9 * sp.scale, width=18 * sp.scale, height=30 * sp.scale).move_to(sp.pt(shoulder_x, y + 15)), SKIN),
            self._block(shoulder_x - 10, y - 4, 20, 30, 9, *sleeve, lift=4))
        ey = y + 32
        fore = Joint([
            _solid(RoundedRectangle(corner_radius=8 * sp.scale, width=16 * sp.scale, height=30 * sp.scale).move_to(sp.pt(shoulder_x, ey + 11)), SKIN),
            self._disc(shoulder_x, ey + 27, 11, SKIN), self._disc(shoulder_x + thumb * 10, ey + 22, 5, SKIN)], sp.pt(shoulder_x, ey))
        arm = Joint([upper, fore.group], sp.pt(shoulder_x, y))
        return arm, fore

    def _build(self, sp: Space) -> None:
        pt = sp.pt
        self.tail = [Joint([self._block(x, y, 34, 20, 7, *TILE[SCARF[i]], lift=4)], pt(x + 17, y + 10)) for i, (x, y, _) in enumerate(TAIL)]
        for joint, (_, _, a) in zip(self.tail, TAIL):
            joint.group.rotate(-a * DEGREES, about_point=joint.marker.get_center())
        back = VGroup(*[j.group for j in self.tail])
        body = VGroup(
            self._block(124, 262, 76, 42, 16, TROUSERS, INK, 5), self._block(120, 296, 42, 26, 10, SHOES, SHOES_EDGE, 4),
            self._block(164, 296, 42, 26, 10, SHOES, SHOES_EDGE, 4), self._block(112, 176, 100, 96, 32, *TILE["present"], lift=8),
            self._block(112, 238, 100, 14, 6, *TILE["read"], lift=4), self._block(94, 226, 40, 34, 10, BAG, BAG_EDGE, 5))
        self.arm_r, self.fore_r = self._arm(202, -1)
        self.arm_l, self.fore_l = self._arm(122, 1)
        neck = VGroup(*[self._block(116 + i * 22, 160, 23, 26, 8, *TILE[k], lift=4) for i, k in enumerate(SCARF)])

        self.tuft = Joint([_solid(_path(sp, TUFT), HAIR)], pt(162, 52))
        eyes, self.pupils = VGroup(), VGroup()
        self.lids = []
        for cx in (138, 182):
            eyes.add(self._disc(cx, 116, 11, PAPER))
            self.pupils.add(self._disc(cx, 116, 6, INK), self._disc(cx + 2, 113, 1.8, PAPER))
            lid = self._disc(cx, 116, 11.6, SKIN)
            lid.set_fill(opacity=0)
            self.lids.append(lid)
        self.brow_l = Joint([self._line("M128 100 L148 100", HAIR, 4.5)], pt(138, 100))
        self.brow_r = Joint([self._line("M172 100 L192 100", HAIR, 4.5)], pt(182, 100))
        self.mouths = {}
        for name, d in MOUTH.items():
            mouth = _path(sp, d, origin=(160, 140))
            mouth.set_fill(INK, opacity=1 if name == "smile" else 0)
            mouth.set_stroke(INK, width=sp.width(3), opacity=1 if name == "smile" else 0)
            mouth.joint_type = LineJointType.ROUND
            self.mouths[name] = mouth
        face = VGroup(self._ellipse(160, 121, 50, 52, SKIN_EDGE), self._ellipse(160, 116, 50, 52, SKIN))
        blush = VGroup(self._disc(124, 134, 7, "#fd736d"), self._disc(196, 134, 7, "#fd736d"))
        blush.set_fill(opacity=0.5)
        ears = VGroup(_solid(_path(sp, "M112 112 l-17 -9 l6 22 Z"), SKIN), _solid(_path(sp, "M208 112 l17 -9 l-6 22 Z"), SKIN))
        self.head = Joint([
            _solid(_path(sp, HAIR_BACK), HAIR), self.tuft.group, ears, face, eyes, *self.lids, self.pupils, self.brow_l.group,
            self.brow_r.group, blush, *self.mouths.values(), _solid(_path(sp, HAIR_FRONT), HAIR), self._line(HEADBAND, GOLD, 4)], pt(160, 160))

        thread = [self._line(THREAD, GOLD_EDGE, 7).shift(DOWN * 4 * sp.scale), self._line(THREAD, GOLD, 7)]
        for k, kind in enumerate(SCARF):
            ang = math.radians(90 * k)
            x, y = 62 + 22 * math.cos(ang), 70 + 22 * math.sin(ang)
            thread += [self._disc(x, y + 3, 7, TILE[kind][1]), self._disc(x, y, 7, TILE[kind][0])]
        self.thread = VGroup(*thread)

        self.upper = VGroup(self.arm_r.group, self.arm_l.group, neck, self.head.group)
        self.mobject = VGroup(back, body, self.upper, self.thread)

    def _ellipse(self, cx, cy, rx, ry, colour):
        return _solid(Circle(radius=1).stretch_to_fit_width(2 * rx * self.space.scale).stretch_to_fit_height(2 * ry * self.space.scale).move_to(self.space.pt(cx, cy)), colour)

    # --- movement ----------------------------------------------------------------------------------------------------

    def _shift(self, key: str, target: float, mobject) -> None:
        mobject.shift(np.array([0.0, target - self._lift[key], 0.0]))
        self._lift[key] = target

    def update(self, t: float) -> None:
        m: Moment = self.timeline.at(t)
        unit = self.space.scale
        lagged = self.timeline.at(t - 0.12).nod
        self._shift("upper", 0.9 * unit * m.sway, self.upper)
        self._shift("thread", 5 * unit * math.sin(2 * math.pi * t / 2.2), self.thread)
        self.head.turn(2 * m.sway + 5 * m.nod)
        self._shift("head", -6 * unit * m.nod, self.head.group)
        self.tuft.turn(-14 * lagged + 4 * m.sway)
        self.arm_l.turn(104 * m.reach + 2 * m.sway)
        self.fore_l.turn(26 * m.reach)
        self.arm_r.turn(-4 * m.reach - 2 * m.sway)
        for i, joint in enumerate(self.tail):
            joint.turn(9 * math.sin(2 * math.pi * t / 1.4 + i * 0.7))
        look = np.array([-3 * unit * m.reach, 0.0, 0.0])
        self.pupils.shift(look - self._pupil)
        self._pupil = look
        for lid in self.lids:
            lid.set_fill(opacity=m.blink)
        if m.mouth != self._shown:
            for name, mouth in self.mouths.items():
                shown = 1 if name == m.mouth else 0
                mouth.set_fill(opacity=shown)
                mouth.set_stroke(opacity=shown)
            self._shown = m.mouth

    def attach(self, scene) -> None:
        """Put her on the scene and keep her moving with the scene's clock."""
        scene.add(self.mobject)
        self.mobject.add_updater(lambda _, dt: self.update(scene.time))  # without `dt` Manim treats a wait as a still picture
