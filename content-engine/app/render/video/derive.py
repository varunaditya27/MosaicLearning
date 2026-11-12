"""Facts a picture needs that are worked out here, in testable Python, so the Manim templates only draw.

`derive` adds them to the scene sent to scenes/entry.py; `cues.part_labels` uses the same numbers to name the parts.
"""
from __future__ import annotations

import json
import math
from fractions import Fraction
from pathlib import Path

from app.generate.models import GRAPH_DOMAIN, SceneBase

_CATALOG = json.loads((Path(__file__).resolve().parents[2] / "assets" / "molecules.json").read_text(encoding="utf-8"))
_ELEMENT_NAMES = {"H": "hydrogen", "C": "carbon", "N": "nitrogen", "O": "oxygen"}
SHELL_NAMES = ("first shell", "second shell", "third shell", "fourth shell")
_SHELL_SIZES = (2, 8, 8, 18)  # enough for the first 20 elements


def shells(protons: int) -> list[int]:
    """Electrons per shell for a neutral atom, filling 2, 8, 8, then the next shell."""
    out, left = [], protons
    for size in _SHELL_SIZES:
        if left <= 0:
            break
        out.append(min(size, left))
        left -= size
    return out


def offspring(parent1: str, parent2: str) -> list[str]:
    """The four boxes of a Punnett square, row by row: each one a gene from parent 2 and one from parent 1."""
    return ["".join(sorted(b + a, key=lambda c: (c.islower(), c))) for b in parent2 for a in parent1]


def graph_y(kind: str, a: float, b: float, x: float) -> float:
    return {"line": a * x + b, "parabola": a * x * x + b, "sine": a * math.sin(x) + b, "exponential": a * 2 ** x + b}[kind]


def _nice_step(span: float, ticks: int = 6) -> float:
    raw = span / ticks
    power = 10 ** math.floor(math.log10(raw))
    return next(m * power for m in (1, 2, 5, 10) if m * power >= raw)


def _signed(value: float, first: bool = False) -> str:
    text = f"{abs(value):g}"
    return (("-" if value < 0 else "") if first else (" - " if value < 0 else " + ")) + text


def graph_equation(kind: str, a: float, b: float) -> str:
    coefficient = {1: "", -1: "-"}.get(a, f"{a:g}")
    body = {"line": f"{coefficient}x", "parabola": f"{coefficient}x^2", "sine": f"{coefficient}\\sin x",
            "exponential": f"{coefficient}\\cdot 2^x" if coefficient not in ("", "-") else f"{coefficient}2^x"}[kind]
    return f"y = {body}" + (_signed(b) if b else "")


def graph_facts(scene) -> dict:
    lo, hi = GRAPH_DOMAIN[scene.graph]
    ys = [graph_y(scene.graph, scene.a, scene.b, lo + (hi - lo) * i / 200) for i in range(201)]
    y_lo, y_hi = min(ys + [0.0]), max(ys + [0.0])
    pad = (y_hi - y_lo) * 0.1 or 1.0
    y_step = _nice_step(y_hi - y_lo + 2 * pad)
    x_step = _nice_step(hi - lo, 8)
    return {
        "equation": graph_equation(scene.graph, scene.a, scene.b),
        "x_range": [lo, hi, x_step],
        "y_range": [math.floor((y_lo - pad) / y_step) * y_step, math.ceil((y_hi + pad) / y_step) * y_step, y_step],
        "points": [{"x": x, "y": round(graph_y(scene.graph, scene.a, scene.b, x), 2)} for x in scene.points],
    }


def molecule_facts(name: str) -> dict:
    entry = _CATALOG[name]
    return {"formula": entry["formula"], "atoms": [{"symbol": s, "x": x, "y": y} for s, x, y in entry["atoms"]],
            "bonds": entry["bonds"], "names": [_ELEMENT_NAMES[s] for s, _, _ in entry["atoms"]]}


def refracted_angle(degrees: int, index: float = 1.5) -> int:
    """Snell's law from air into glass: sin(i) = n sin(r)."""
    return round(math.degrees(math.asin(math.sin(math.radians(degrees)) / index)))


def probability_paths(scene) -> list[dict]:
    """Every end of the tree: its names and the product of the chances along the way, as a fraction."""
    first = [(o.name, Fraction(o.chance)) for o in scene.stage1]
    second = [(o.name, Fraction(o.chance)) for o in scene.stage2]
    if not second:
        return [{"names": [n], "chance": str(p)} for n, p in first]
    return [{"names": [n1, n2], "chance": str(p1 * p2)} for n1, p1 in first for n2, p2 in second]


def derive(scene: SceneBase) -> dict:
    """Everything the template for this scene needs beyond the scene's own fields."""
    k = scene.kind
    if k == "atom":
        return {"shells": shells(scene.protons)}
    if k == "punnett":
        return {"offspring": offspring(scene.parent1, scene.parent2)}
    if k == "graph":
        return graph_facts(scene)
    if k == "molecule":
        return molecule_facts(scene.molecule)
    if k == "rays":
        return {"second": refracted_angle(scene.angle) if scene.rays == "refraction" else scene.angle}
    if k == "probability":
        return {"paths": probability_paths(scene)}
    return {}
