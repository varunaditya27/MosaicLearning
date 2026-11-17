"""Mira, the presenter, drawn with Manim shapes from the same geometry as the web version (frontend/components/companion/characters/mira).

Coordinates below are the web drawing's, 280 wide and 340 tall with y pointing down; `Space` maps them into the scene. Every
moving part is a `Joint`: a group plus an invisible marker at the place it turns about, so a part that is carried along by
its parent still turns about the right point.
"""
from __future__ import annotations

import math
import re

import numpy as np
from manim import CapStyleType, Circle, DEGREES, DOWN, Dot, LineJointType, RoundedRectangle, VGroup, VMobject

from .timeline import Moment, Timeline

INK, PAPER = "#0d172f", "#fbfbf5"
TILE = {"read": ("#ffdc3a", "#d2a400"), "practice": ("#fd736d", "#cc3d3d"), "present": ("#245fd4", "#033ba6"), "watch": ("#6de6ae", "#1fa96e")}
STROKE_UNIT = 0.01  # one unit of Manim stroke width is this many scene units

MOUTH = {
    "closed": "M-11 0 Q0 -1 11 0 Q0 4 -11 0 Z",
    "smile": "M-14 -2 Q0 12 14 -2 Q0 5 -14 -2 Z",
    "small": "M-9 -3 Q0 18 9 -3 Q0 1 -9 -3 Z",
    "wide": "M-17 -5 Q0 28 17 -5 Q0 0 -17 -5 Z",
    "oo": "M-6 4 Q0 -4 6 4 Q0 12 -6 4 Z",
    "teeth": "M-15 -4 Q0 9 15 -4 L12 5 Q0 14 -12 5 Z",
    "round": "M-8 4 Q0 -6 8 4 Q0 14 -8 4 Z",
}


class Space:
    """Maps the web drawing into the scene: `scale` scene units per drawing unit, feet on `feet_y`, centred on `centre_x` (the drawing's own middle is x = 140)."""

    def __init__(self, scale: float, centre_x: float, feet_y: float) -> None:
        self.scale, self.centre_x, self.feet_y = scale, centre_x, feet_y

    def pt(self, x: float, y: float) -> np.ndarray:
        return np.array([self.centre_x + (x - 140) * self.scale, self.feet_y + (322 - y) * self.scale, 0.0])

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


SKIN, SKIN_EDGE, HAIR, HAIR_LIGHT, GOLD, GOLD_EDGE = "#f3cfae", "#dba983", "#2a1d2e", "#5a4560", "#ffd34a", "#c99a10"
TROUSERS, SHOE, SHOE_EDGE, IRIS, CORAL = "#233067", "#fbfbf5", "#c4c4b6", "#3b2a20", "#fd736d"
HAIR_BACK = "M88 112 C84 56 118 36 142 38 C176 36 198 62 192 112 C192 136 196 154 188 164 C176 168 166 160 162 150 L118 150 C114 160 104 168 92 164 C84 154 88 134 88 112 Z"
HAIR_FRONT = "M92 108 C90 66 116 46 144 50 C172 48 192 70 188 106 C182 90 172 80 158 78 C152 90 128 92 118 80 C106 84 96 94 92 108 Z"
LOCK = "M138 52 C128 26 162 16 168 38 C158 36 152 44 154 54 Z"
TUNIC = "M104 178 C104 166 120 160 140 160 C160 160 176 166 176 178 L184 264 C184 274 178 280 168 280 L112 280 C102 280 96 274 96 264 Z"
BADGE = (("read", 0, 0), ("practice", 1, 0), ("watch", 0, 1), ("present", 1, 1))


class Mira:
    """The presenter. `mobject` goes into the scene; the scene calls `update(t)` every frame with its own clock."""

    def __init__(self, timeline: Timeline, scale: float = 0.009, centre_x: float = 7.6, feet_y: float = -4.18) -> None:
        self.timeline = timeline
        self.space = sp = Space(scale, centre_x, feet_y)
        self._build(sp)
        self._shown = "smile"
        self._pupil = np.zeros(3)
        self._lift = {"upper": 0.0, "head": 0.0}

    # --- drawing -----------------------------------------------------------------------------------------------------

    def _round(self, x, y, w, h, r, colour):
        sp = self.space
        return _solid(RoundedRectangle(corner_radius=r * sp.scale, width=w * sp.scale, height=h * sp.scale).move_to(sp.pt(x + w / 2, y + h / 2)), colour)

    def _block(self, x, y, w, h, r, fill, edge, lift=6):
        return VGroup(self._round(x, y + lift, w, h, r, edge), self._round(x, y, w, h, r, fill))

    def _disc(self, cx, cy, r, colour):
        return _solid(Circle(radius=r * self.space.scale).move_to(self.space.pt(cx, cy)), colour)

    def _ellipse(self, cx, cy, rx, ry, colour):
        return _solid(Circle(radius=1).stretch_to_fit_width(2 * rx * self.space.scale).stretch_to_fit_height(2 * ry * self.space.scale).move_to(self.space.pt(cx, cy)), colour)

    def _line(self, d, colour, width):
        mob = _path(self.space, d)
        mob.set_fill(opacity=0)
        mob.set_stroke(colour, width=self.space.width(width))
        mob.cap_style, mob.joint_type = CapStyleType.ROUND, LineJointType.ROUND
        return mob

    def _arm(self, shoulder_x: float, thumb: int):
        sp, y = self.space, 184
        sleeve = TILE["present"]
        upper = VGroup(
            self._round(shoulder_x - 9, y + 5, 18, 30, 9, SKIN_EDGE), self._round(shoulder_x - 9, y, 18, 30, 9, SKIN),
            self._block(shoulder_x - 10.5, y - 4, 21, 32, 10, *sleeve, lift=4), self._round(shoulder_x - 10.5, y + 20, 21, 7, 3.5, GOLD))
        wy = y + 32 + 26
        hand = Joint([self._ellipse(shoulder_x, wy + 9, 10.5, 11.5, SKIN), self._ellipse(shoulder_x + thumb * 10, wy + 5, 4.5, 6.5, SKIN)], sp.pt(shoulder_x, wy))
        fore = Joint([self._round(shoulder_x - 8, y + 28, 16, 30, 8, SKIN), hand.group], sp.pt(shoulder_x, y + 32))
        arm = Joint([upper, fore.group], sp.pt(shoulder_x, y))
        return arm, fore, hand

    def _build(self, sp: Space) -> None:
        pt = sp.pt
        shadow = self._ellipse(140, 326, 62, 7, INK)
        shadow.set_fill(opacity=0.12)
        legs = VGroup(
            self._block(108, 258, 64, 46, 16, "#233067", INK, 5), self._block(110, 292, 26, 30, 11, "#233067", INK, 4),
            self._block(144, 292, 26, 30, 11, "#233067", INK, 4), self._block(102, 304, 40, 22, 11, SHOE, SHOE_EDGE, 4),
            self._block(138, 304, 40, 22, 11, SHOE, SHOE_EDGE, 4), self._round(106, 318, 32, 5, 2.5, CORAL), self._round(142, 318, 32, 5, 2.5, CORAL))
        tunic_edge = _solid(_path(sp, TUNIC), TILE["present"][1]).shift(DOWN * 6 * sp.scale)
        neck = self._round(131, 146, 18, 26, 8, SKIN_EDGE)
        body = VGroup(
            neck, tunic_edge, _solid(_path(sp, TUNIC), TILE["present"][0]), self._round(96, 266, 88, 14, 7, TILE["read"][0]),
            _solid(_path(sp, "M124 160 L140 184 L156 160 Z"), PAPER), _solid(_path(sp, "M130 160 L140 175 L150 160 Z"), SKIN))

        badge = [self._round(130, 209, 20, 26, 5, GOLD_EDGE), self._round(130, 206, 20, 26, 5, PAPER)]
        badge += [self._round(133 + cx * 8, 210 + cy * 8, 7, 7, 2, TILE[kind][0]) for kind, cx, cy in BADGE]
        self.lanyard = Joint([self._line("M127 162 L140 208 M153 162 L140 208", GOLD, 4), *badge], pt(140, 164))

        self.arm_r, self.fore_r, self.hand_r = self._arm(176, -1)
        self.arm_l, self.fore_l, self.hand_l = self._arm(104, 1)

        self.lock = Joint([_solid(_path(sp, LOCK), HAIR)], pt(146, 52))
        eyes, self.pupils, self.lids = VGroup(), VGroup(), []
        for cx in (122, 158):
            eyes.add(self._ellipse(cx, 114, 9, 10, PAPER))
            self.pupils.add(self._disc(cx, 114, 6.2, IRIS), self._disc(cx, 114, 3.1, INK), self._disc(cx + 2.2, 111.5, 1.8, PAPER))
            lid = self._ellipse(cx, 114, 9.6, 10.6, SKIN)
            lid.set_fill(opacity=0)
            self.lids.append(lid)
        glasses = VGroup()
        for cx in (122, 158):
            ring = Circle(radius=15.5 * sp.scale).move_to(pt(cx, 114))
            ring.set_fill("#ffffff", opacity=0.16)
            ring.set_stroke(INK, width=sp.width(3.2))
            glasses.add(ring)
        glasses.add(self._line("M137.5 112 Q140 109 142.5 112 M106.6 111 L97 108 M173.4 111 L183 108", INK, 3.2),
                    self._line("M112 106 C116 100 124 99 130 103", "#ffffff", 2.4).set_stroke(opacity=0.55))
        glasses.add(self._line("M112 109 L106 103 M168 109 L174 103", INK, 2.6))
        self.brow_l = Joint([self._line("M109 94 Q122 88 135 93", HAIR, 5)], pt(122, 93))
        self.brow_r = Joint([self._line("M145 93 Q158 88 171 94", HAIR, 5)], pt(158, 93))
        self.mouths = {}
        for name, d in MOUTH.items():
            mouth = _path(sp, d, origin=(140, 144))
            mouth.set_fill(INK, opacity=1 if name == "smile" else 0)
            mouth.set_stroke(INK, width=sp.width(3), opacity=1 if name == "smile" else 0)
            mouth.joint_type = LineJointType.ROUND
            self.mouths[name] = mouth
        face = VGroup(self._ellipse(140, 122, 46, 50, SKIN_EDGE), self._ellipse(140, 118, 46, 50, SKIN))
        blush = VGroup(self._disc(111, 134, 7, CORAL), self._disc(169, 134, 7, CORAL))
        blush.set_fill(opacity=0.45)
        nose = self._line("M140 118 C136 128 137 132 142 131", SKIN_EDGE, 3.4)
        ears = VGroup(self._ellipse(94, 124, 7, 10, SKIN), self._ellipse(186, 124, 7, 10, SKIN))
        self.head = Joint([
            _solid(_path(sp, HAIR_BACK), HAIR), ears, face, blush, nose, eyes, *self.lids, self.pupils, glasses, self.brow_l.group,
            self.brow_r.group, *self.mouths.values(), _solid(_path(sp, HAIR_FRONT), HAIR),
            self._line("M118 62 C134 54 158 56 172 68", HAIR_LIGHT, 3.2).set_stroke(opacity=0.8), self.lock.group], pt(140, 166))

        self.upper = VGroup(body, self.lanyard.group, self.arm_r.group, self.arm_l.group, self.head.group)
        self.mobject = VGroup(shadow, legs, self.upper)

    # --- movement ----------------------------------------------------------------------------------------------------

    def _shift(self, key: str, target: float, mobject) -> None:
        mobject.shift(np.array([0.0, target - self._lift[key], 0.0]))
        self._lift[key] = target

    def update(self, t: float) -> None:
        m: Moment = self.timeline.at(t)
        unit = self.space.scale
        lagged = self.timeline.at(t - 0.12).nod
        self._shift("upper", 0.9 * unit * m.sway, self.upper)
        self.head.turn(2 * m.sway + 5 * m.nod)
        self._shift("head", -6 * unit * m.nod, self.head.group)
        self.lock.turn(-14 * lagged + 4 * m.sway + 3 * math.sin(2 * math.pi * t / 2.2))
        self.lanyard.turn(3 * math.sin(2 * math.pi * t / 1.5))
        self.arm_l.turn(104 * m.reach + 2 * m.sway)
        self.fore_l.turn(26 * m.reach)
        self.hand_l.turn(-8 * m.reach + 10 * m.reach * math.sin(2 * math.pi * t / 0.8))
        self.arm_r.turn(-4 * m.reach - 2 * m.sway)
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
        """Put Mira on the scene and keep it moving with the scene's clock."""
        scene.add(self.mobject)
        self.mobject.add_updater(lambda _, dt: self.update(scene.time))  # without `dt` Manim treats a wait as a still picture
