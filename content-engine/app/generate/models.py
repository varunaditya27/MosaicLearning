"""Schemas the LLM fills in (flat, all fields required) and converters to the contract bodies.

Contract bodies: contracts/schemas/generated-content.json ($defs text_body, quiz_body, slides_body).
"""
from __future__ import annotations

import difflib
import re
from fractions import Fraction
from pathlib import Path
from typing import Annotated, Literal, Union

from pydantic import Field, model_validator

from app.llm.base import Draft

CRITERIA = ("curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness", "clarity",
            "language_quality")

# Only these LaTeX commands may appear in an equation. Anything else (\input, \write, \def, ...)
# could read files or run code inside the LaTeX process, so it is rejected before rendering.
LATEX_COMMANDS = {
    "frac", "sqrt", "times", "cdot", "div", "pm", "mp", "pi", "theta", "alpha", "beta", "gamma", "delta",
    "Delta", "lambda", "mu", "sigma", "Sigma", "omega", "Omega", "phi", "rho", "tau", "epsilon", "sum", "int",
    "prod", "infty", "leq", "geq", "neq", "approx", "to", "rightarrow", "leftarrow", "Rightarrow", "mathrm",
    "sin", "cos", "tan", "log", "ln", "exp", "lim", "partial", "left", "right", "ldots", "cdots",
    "propto", "equiv", "vec", "hat", "bar", "overline", "quad", "text", "xrightarrow", "longrightarrow",
    "rightleftharpoons", "uparrow", "downarrow", "mathbf", "le", "ge", "ne", "angle", "circ",
}
_LATEX_CHARS = re.compile(r"^[A-Za-z0-9\s+\-=*/()\[\]{}^_.,:;|<>!'\\%]+$")


def check_latex(src: str) -> str:
    src = src.strip()
    if not src or len(src) > 120:
        raise ValueError("equation must be 1-120 characters")
    if not _LATEX_CHARS.match(src):
        raise ValueError("equation contains characters outside the allowed set")
    for cmd in re.findall(r"\\([A-Za-z]+|.)", src):
        if cmd not in LATEX_COMMANDS and cmd not in {"{", "}", ",", ";", "!", "%", "|", " "}:
            raise ValueError(f"LaTeX command \\{cmd} is not allowed")
    if src.count("{") != src.count("}"):
        raise ValueError("unbalanced braces in equation")
    return src


class Section(Draft):
    heading: str = Field(description="Short section heading")
    body_md: str = Field(description="Section text in Markdown")


class TextDraft(Draft):
    title: str
    sections: list[Section] = Field(description="3 to 8 sections")

    @model_validator(mode="after")
    def _check(self) -> "TextDraft":
        if not self.title.strip() or not 1 <= len(self.sections) <= 10:
            raise ValueError("need a title and between 1 and 10 sections")
        if any(not s.heading.strip() or not s.body_md.strip() for s in self.sections):
            raise ValueError("every section needs a heading and body_md")
        return self

    def body(self) -> dict:
        return self.model_dump()


class QuizItem(Draft):
    type: Literal["mcq", "true_false", "short_answer"]
    prompt: str
    options: list[str] = Field(description="2 to 6 choices for mcq, otherwise an empty list")
    answer_index: int = Field(description="Index of the correct option for mcq, otherwise -1")
    answer_bool: bool = Field(description="Correct answer for true_false, otherwise false")
    answer_text: str = Field(description="Model answer for short_answer, otherwise an empty string")
    explanation: str


class QuizDraft(Draft):
    questions: list[QuizItem]

    @model_validator(mode="after")
    def _check(self) -> "QuizDraft":
        if not self.questions:
            raise ValueError("need at least one question")
        for i, q in enumerate(self.questions):
            if not q.prompt.strip() or not q.explanation.strip():
                raise ValueError(f"question {i}: prompt and explanation must not be empty")
            if q.type == "mcq":
                if not 2 <= len(q.options) <= 6 or not 0 <= q.answer_index < len(q.options):
                    raise ValueError(f"question {i}: mcq needs 2-6 options and a valid answer_index")
                if len(set(q.options)) != len(q.options):
                    raise ValueError(f"question {i}: options must be distinct")
            elif q.type == "short_answer" and not q.answer_text.strip():
                raise ValueError(f"question {i}: short_answer needs answer_text")
        return self

    def body(self) -> dict:
        out = []
        for q in self.questions:
            if q.type == "mcq":
                out.append({"type": "mcq", "prompt": q.prompt, "options": q.options,
                            "answer_index": q.answer_index, "explanation": q.explanation})
            elif q.type == "true_false":
                out.append({"type": "true_false", "prompt": q.prompt, "answer": q.answer_bool,
                            "explanation": q.explanation})
            else:
                out.append({"type": "short_answer", "prompt": q.prompt, "answer": q.answer_text,
                            "explanation": q.explanation})
        return {"questions": out}


class Slide(Draft):
    title: str = Field(description="At most 50 characters")
    key_points: list[str] = Field(description="0 to 4 short statements, each at most 90 characters")
    explanation: str = Field(description="The idea in plain words, at most 260 characters, or an empty string")
    example: str = Field(description="A worked example with real numbers or steps, at most 320 characters, or an empty string")
    question: str = Field(description="A check-yourself question, at most 200 characters, or an empty string")
    answer: str = Field(description="The answer to the question, at most 200 characters, or an empty string")


SLIDE_LIMITS = {"title": 50, "explanation": 260, "example": 320, "question": 200, "answer": 200}


class SlidesDraft(Draft):
    """A self-study deck: a student can learn from it without a teacher, and no slide is crowded."""

    deck_title: str = Field(description="At most 70 characters")
    slides: list[Slide] = Field(description="8 to 28 slides, as many as the lecture needs")

    @model_validator(mode="after")
    def _check(self) -> "SlidesDraft":
        if not self.deck_title.strip() or len(self.deck_title) > 70:
            raise ValueError("deck_title must be 1-70 characters")
        if not 8 <= len(self.slides) <= 28:
            raise ValueError("need 8 to 28 slides, as many as the lecture needs")
        for i, s in enumerate(self.slides):
            where = f"slide {i + 1}"
            for field, limit in SLIDE_LIMITS.items():
                if len(getattr(s, field)) > limit:
                    raise ValueError(f"{where}: {field} is over {limit} characters")
            if not s.title.strip():
                raise ValueError(f"{where}: title must not be empty")
            if len(s.key_points) > 4 or any(not p.strip() or len(p) > 90 for p in s.key_points):
                raise ValueError(f"{where}: key points must number at most 4 and be at most 90 characters each")
            if bool(s.question.strip()) != bool(s.answer.strip()):
                raise ValueError(f"{where}: question and answer must both be filled or both empty")
            if not (s.key_points or s.explanation.strip() or s.example.strip() or s.question.strip()):
                raise ValueError(f"{where}: the slide has no content")
        if sum(1 for s in self.slides if s.question.strip()) < 2:
            raise ValueError("at least 2 slides need a check-yourself question")
        from app.render.slides_pdf import split_crowded  # the real layout decides what is too crowded

        self.slides = [Slide(title=s["title"], key_points=s["bullets"], explanation=s["explanation"], example=s["example"],
                             question=s["question"], answer=s["answer"]) for s in split_crowded(self.body()["slides"])]
        return self

    def body(self) -> dict:
        return {"deck_title": self.deck_title,
                "slides": [{"title": s.title, "bullets": s.key_points, "explanation": s.explanation,
                            "example": s.example, "question": s.question, "answer": s.answer}
                           for s in self.slides]}


# Icons come from the bundled Tabler Icons set (app/assets/icons). The names are listed in the prompt, not in the
# schema: providers reject a schema that repeats a list this long. A wrong name is corrected to the closest real one.
ICON_NAMES = tuple(sorted(p.stem for p in (Path(__file__).resolve().parents[1] / "assets" / "icons").glob("*.svg")))
Icon = str


def fix_icon(name: str) -> str:
    """A known icon name, the closest one to a near miss, or none."""
    name = name.strip().lower().replace("_", "-").replace(" ", "-")
    if name in ICON_NAMES or name == "none":
        return name
    close = difflib.get_close_matches(name, ICON_NAMES, n=1, cutoff=0.75)
    return close[0] if close else "none"


class SceneBase(Draft):
    heading: str = Field(description="Scene title, at most 50 characters")
    narration: str = Field(description="What the narrator says, 1 to 4 plain sentences, 60 to 450 characters. It "
                                       "explains what the picture shows and must not repeat the words on screen")


class Bullets(SceneBase):
    """A recap of 2 to 4 very short points. Use at most twice in a plan, preferably only at the end."""

    kind: Literal["bullets"]
    items: list[str]


class Flow(SceneBase):
    """A process as 2 to 5 boxes joined by arrows."""

    kind: Literal["flow"]
    steps: list[str] = Field(description="Box labels, at most 25 characters each")
    icons: list[Icon] = Field(description="One icon name per step from the icon list, or none, or an empty list")


class Equation(SceneBase):
    """One formula, large, with up to 3 short lines saying what each symbol means."""

    kind: Literal["equation"]
    equation: str = Field(description="LaTeX")
    captions: list[str]


class Compare(SceneBase):
    """Two columns side by side."""

    kind: Literal["compare"]
    left_title: str
    left_items: list[str]
    right_title: str
    right_items: list[str]


class Steps(SceneBase):
    """A worked example: 2 to 5 lines of LaTeX that appear one after another, each with an optional short note."""

    kind: Literal["steps"]
    lines: list[str] = Field(description="LaTeX, one line of working each")
    notes: list[str] = Field(description="A short note per line (at most 40 characters), or an empty list")


class Fractions(SceneBase):
    """Fractions drawn as bars or pies, shaded. Several fractions show equivalence or comparison."""

    kind: Literal["fractions"]
    fractions: list[str] = Field(description='1 to 3 fractions like "3/4", numerator not above the denominator, denominator 2 to 12')
    style: Literal["bar", "pie"]


class NumberLine(SceneBase):
    """A number line from start to end with labelled points."""

    kind: Literal["numberline"]
    start: float
    end: float
    points: list[float] = Field(description="1 to 6 values between start and end")
    labels: list[str] = Field(description="A label per point (at most 12 characters), or an empty list")


class Chart(SceneBase):
    """A bar chart or line chart of 2 to 6 values."""

    kind: Literal["chart"]
    style: Literal["bar", "line"]
    labels: list[str] = Field(description="At most 14 characters each")
    values: list[float] = Field(description="Not negative, one per label")
    unit: str = Field(description="Unit or axis name, at most 20 characters, or an empty string")


class Cycle(SceneBase):
    """A repeating process: 3 to 6 stages in a circle joined by arrows."""

    kind: Literal["cycle"]
    center: str = Field(description="Name of the cycle, at most 30 characters")
    stages: list[str] = Field(description="At most 26 characters each")
    icons: list[Icon] = Field(description="One icon name per stage from the icon list, or none, or an empty list")


class Diagram(SceneBase):
    """A subject in the middle with 2 to 6 labelled parts around it."""

    kind: Literal["diagram"]
    center: str = Field(description="The subject, at most 30 characters")
    center_icon: Icon = Field(description="An icon name from the icon list, or none")
    parts: list[str] = Field(description="At most 40 characters each")
    icons: list[Icon] = Field(description="One icon name per part from the icon list, or none, or an empty list")


class Force(Draft):
    label: str = Field(description="At most 24 characters, for example Push 20 N")
    direction: Literal["left", "right", "up", "down"]
    size: int = Field(description="1 small, 2 medium, 3 large")


class Forces(SceneBase):
    """An object with 1 to 4 force arrows, each in a different direction."""

    kind: Literal["forces"]
    object: str = Field(description="At most 20 characters")
    forces: list[Force]


SHAPE_LABELS = {"triangle": 3, "right_triangle": 3, "rectangle": 2, "circle": 1}


class Shape(SceneBase):
    """A geometric shape with its measurements written on it."""

    kind: Literal["shape"]
    shape: Literal["triangle", "right_triangle", "rectangle", "circle"]
    labels: list[str] = Field(description="Measurements, at most 16 characters each: triangle and right_triangle "
                                          "bottom, left, right; rectangle width, height; circle radius")
    caption: str = Field(description="A formula or name under the shape, at most 40 characters, or an empty string")


class Timeline(SceneBase):
    """3 to 6 events in order along a line."""

    kind: Literal["timeline"]
    events: list[str] = Field(description='"when: what" at most 60 characters each')


class Species(Draft):
    formula: str = Field(description="With its coefficient, for example 2H_2 or CO_2")
    name: str = Field(description="Plain name, at most 20 characters, for example hydrogen")


class Reaction(SceneBase):
    """A chemical equation: 1 to 3 reactants, an arrow, 1 to 3 products."""

    kind: Literal["reaction"]
    reactants: list[Species]
    products: list[Species]
    condition: str = Field(description="Written over the arrow, at most 20 characters, for example heat, or an empty string")


class Atom(SceneBase):
    """An atom of one of the first 20 elements: nucleus and electron shells."""

    kind: Literal["atom"]
    name: str = Field(description="Element name, at most 20 characters")
    symbol: str = Field(description="One or two letters")
    protons: int = Field(description="1 to 20")
    neutrons: int = Field(description="0 to 40")


MOLECULES = ("water", "carbon_dioxide", "methane", "ammonia", "oxygen", "hydrogen", "nitrogen")


class Molecule(SceneBase):
    """A ball-and-stick model of a molecule."""

    kind: Literal["molecule"]
    molecule: Literal["water", "carbon_dioxide", "methane", "ammonia", "oxygen", "hydrogen", "nitrogen"]


ORGANELLES = ("cell_membrane", "cell_wall", "cytoplasm", "nucleus", "mitochondria", "chloroplast", "vacuole")
PLANT_ONLY = {"cell_wall", "chloroplast"}


class Cell(SceneBase):
    """A plant or animal cell with 2 to 6 of its parts labelled, in the order they are spoken."""

    kind: Literal["cell"]
    cell: Literal["animal", "plant"]
    labels: list[Literal["cell_membrane", "cell_wall", "cytoplasm", "nucleus", "mitochondria", "chloroplast", "vacuole"]]


class Punnett(SceneBase):
    """A Punnett square for a cross of two parents with one gene each."""

    kind: Literal["punnett"]
    parent1: str = Field(description="Two letters, for example Tt")
    parent2: str = Field(description="Two letters of the same gene, for example Tt")
    caption: str = Field(description="The result in words, at most 40 characters, for example 3 tall : 1 short")


CIRCUIT_PARTS = {"simple": 2, "series": 3, "parallel": 3}


class Circuit(SceneBase):
    """A circuit with moving current. simple: battery, bulb. series and parallel: battery, bulb, bulb."""

    kind: Literal["circuit"]
    circuit: Literal["simple", "series", "parallel"]
    labels: list[str] = Field(description="Battery first, then the bulbs; at most 16 characters each, for example Battery 6 V")


WAVE_MARKS = {"transverse": ("wavelength", "amplitude", "crest", "trough"), "longitudinal": ("wavelength", "compression", "rarefaction")}


class Wave(SceneBase):
    """A moving wave with 1 to 4 of its features marked, in the order they are spoken."""

    kind: Literal["wave"]
    wave: Literal["transverse", "longitudinal"]
    marks: list[Literal["wavelength", "amplitude", "crest", "trough", "compression", "rarefaction"]] = Field(
        description="transverse: wavelength, amplitude, crest, trough. longitudinal: wavelength, compression, rarefaction")


GRAPH_DOMAIN = {"line": (-5.0, 5.0), "parabola": (-4.0, 4.0), "sine": (-6.5, 6.5), "exponential": (-3.0, 4.0)}


class Graph(SceneBase):
    """A graph of y = a x + b (line), a x^2 + b (parabola), a sin x + b (sine) or a 2^x + b (exponential)."""

    kind: Literal["graph"]
    graph: Literal["line", "parabola", "sine", "exponential"]
    a: float
    b: float
    points: list[float] = Field(description="0 to 3 values of x to mark on the curve, inside its range")


RAY_MARKS = {
    "reflection": ("incident ray", "reflected ray", "normal", "angle of incidence", "angle of reflection"),
    "refraction": ("incident ray", "refracted ray", "normal", "angle of incidence", "angle of refraction"),
    "convex_lens": ("principal axis", "focus", "parallel rays", "refracted rays"),
    "concave_lens": ("principal axis", "focus", "parallel rays", "diverging rays"),
}


class Rays(SceneBase):
    """A light-ray diagram with 1 to 5 features marked, in the order they are spoken."""

    kind: Literal["rays"]
    rays: Literal["reflection", "refraction", "convex_lens", "concave_lens"]
    angle: int = Field(description="Angle of the incident ray to the normal, 20 to 70 (mirror and glass only)")
    marks: list[Literal["incident ray", "reflected ray", "refracted ray", "normal", "angle of incidence", "angle of reflection",
                        "angle of refraction", "principal axis", "focus", "parallel rays", "refracted rays", "diverging rays"]] = Field(
        description="reflection: incident ray, reflected ray, normal, angle of incidence, angle of reflection. refraction: "
                    "incident ray, refracted ray, normal, angle of incidence, angle of refraction. lenses: principal axis, "
                    "focus, parallel rays, refracted rays (convex) or diverging rays (concave)")


SOLID_LABELS = {"cube": 1, "cuboid": 3, "cylinder": 2, "cone": 2, "sphere": 1}


class Solid(SceneBase):
    """A solid with its measurements. cube: side. cuboid: length, width, height. cylinder, cone: radius, height. sphere: radius."""

    kind: Literal["solid"]
    solid: Literal["cube", "cuboid", "cylinder", "cone", "sphere"]
    labels: list[str] = Field(description="Measurements in the order above, at most 16 characters each, for example 5 cm")
    caption: str = Field(description="The formula, at most 40 characters, for example V = l x w x h, or an empty string")


class Outcome(Draft):
    name: str = Field(description="At most 14 characters, for example heads")
    chance: str = Field(description="A fraction like 1/2")


class Probability(SceneBase):
    """A tree diagram of one or two stages. Each stage lists its outcomes and their chances, which add up to 1."""

    kind: Literal["probability"]
    stage1: list[Outcome]
    stage2: list[Outcome] = Field(description="The second stage, or an empty list for a one-stage tree")


class Table(SceneBase):
    """A table of 2 to 4 columns and 2 to 5 rows."""

    kind: Literal["table"]
    columns: list[str] = Field(description="At most 16 characters each")
    rows: list[list[str]] = Field(description="Each row has one cell per column, at most 20 characters each")


class Particles(SceneBase):
    """Particles of 1 to 3 states of matter, moving."""

    kind: Literal["particles"]
    states: list[Literal["solid", "liquid", "gas"]] = Field(description="1 to 3 different states")
    notes: list[str] = Field(description="A short note per state (at most 24 characters), or an empty list")


class Pyramid(SceneBase):
    """Layers of a pyramid such as an energy pyramid, bottom layer first."""

    kind: Literal["pyramid"]
    levels: list[str] = Field(description="2 to 5 layers, bottom first, at most 22 characters each")
    amounts: list[str] = Field(description="An amount per layer (at most 8 characters, for example 10%), or an empty list")


Scene = Annotated[
    Union[Bullets, Flow, Equation, Compare, Steps, Fractions, NumberLine, Chart, Cycle, Diagram, Forces, Shape, Timeline,
          Reaction, Atom, Molecule, Cell, Punnett, Circuit, Wave, Graph, Rays, Solid, Probability, Table, Particles, Pyramid],
    Field(discriminator="kind"),
]
_FORMULA = re.compile(r"^[0-9]{0,2}[A-Z][A-Za-z0-9_{}()^+\-]{0,18}$")
_FRACTION = re.compile(r"^(\d{1,2})/(\d{1,2})$")


_SYMBOLS = {r"\times": "×", r"\div": "÷", r"\cdot": "·", r"\pi": "π", r"\pm": "±", r"\leq": "≤", r"\le": "≤",
            r"\geq": "≥", r"\ge": "≥", r"\neq": "≠", r"\approx": "≈", r"\rightarrow": "→", r"\to": "→",
            r"\theta": "θ", r"\alpha": "α", r"\beta": "β", r"\Delta": "Δ", r"\infty": "∞"}


def plain(text: str) -> str:
    """A label is plain text: LaTeX left in it by the model becomes readable symbols."""
    if "\\" not in text:
        return text
    text = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", text)
    for tex, symbol in sorted(_SYMBOLS.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(re.escape(tex) + r"(?![A-Za-z])", symbol, text)
    return re.sub(r"\\[A-Za-z]+|[{}\\]", "", text)


def _trim(text: str, limit: int) -> str:
    """Shorten a label to the limit at a word boundary, with an ellipsis."""
    text = plain(text).strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0] if " " in text[: limit - 1] else text[: limit - 1]
    return cut.rstrip(" ,;:-") + "…"


def _trim_narration(text: str, limit: int = 450) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
    return cut[: end + 1] if end > 100 else _trim(text, limit)


def _align(values: list[str], count: int, filler: list[str] | str) -> list[str]:
    """An optional per-item list: empty stays empty, otherwise cut or padded to one entry per item."""
    if not values:
        return []
    out = values[:count]
    while len(out) < count:
        out.append(filler[len(out)] if isinstance(filler, list) else filler)
    return out


def _genotype(text: str) -> str:
    """Two letters of one gene, the capital first: tT becomes Tt."""
    text = text.strip()
    return "".join(sorted(text, key=lambda c: (c.islower(), c))) if len(text) == 2 and text.isalpha() else text


def coerce_scene(s: SceneBase) -> SceneBase:
    """Repair what is safe to repair (too long, too many, misaligned) so a plan is not rejected over trimmable details.

    Anything that cannot be repaired without changing its meaning is left alone for check_scene to reject.
    """
    s.heading = _trim(s.heading, 50)
    s.narration = _trim_narration(s.narration)
    k = s.kind
    if k == "bullets":
        s.items = [_trim(t, 60) for t in s.items[:4]]
    elif k == "flow":
        s.steps = [_trim(t, 25) for t in s.steps[:5]]
        s.icons = _align([fix_icon(i) for i in s.icons], len(s.steps), "none")
    elif k == "equation":
        s.captions = [_trim(t, 60) for t in s.captions[:3]]
    elif k == "compare":
        s.left_title, s.right_title = _trim(s.left_title, 30), _trim(s.right_title, 30)
        s.left_items = [_trim(t, 60) for t in s.left_items[:4]]
        s.right_items = [_trim(t, 60) for t in s.right_items[:4]]
    elif k == "steps":
        s.lines = [t.strip() for t in s.lines[:5]]
        s.notes = _align([_trim(t, 40) for t in s.notes], len(s.lines), "")
    elif k == "fractions":
        s.fractions = [t.strip() for t in s.fractions[:3]]
    elif k == "numberline":
        s.points = s.points[:6]
        if s.points:  # a point outside the line widens it
            s.start, s.end = min(s.start, *s.points), max(s.end, *s.points)
        s.labels = _align([_trim(t, 12) for t in s.labels], len(s.points), [f"{p:g}" for p in s.points])
    elif k == "chart":
        n = min(len(s.labels), len(s.values), 6)
        s.labels = [_trim(t, 14) for t in s.labels[:n]]
        s.values = s.values[:n]
        s.unit = _trim(s.unit, 20)
    elif k == "cycle":
        s.center = _trim(s.center, 30)
        s.stages = [_trim(t, 26) for t in s.stages[:6]]
        s.icons = _align([fix_icon(i) for i in s.icons], len(s.stages), "none")
    elif k == "diagram":
        s.center, s.center_icon = _trim(s.center, 30), fix_icon(s.center_icon)
        s.parts = [_trim(t, 40) for t in s.parts[:6]]
        s.icons = _align([fix_icon(i) for i in s.icons], len(s.parts), "none")
    elif k == "forces":
        s.object = _trim(s.object, 20)
        seen, forces = set(), []
        for f in s.forces:
            if f.direction not in seen and len(forces) < 4:
                seen.add(f.direction)
                forces.append(Force(label=_trim(f.label, 24), direction=f.direction, size=min(3, max(1, f.size))))
        s.forces = forces
    elif k == "shape":
        s.labels = [_trim(t, 16) for t in s.labels[: SHAPE_LABELS[s.shape]]]
        s.caption = _trim(s.caption, 40)
    elif k == "timeline":
        s.events = [_trim(t, 60) for t in s.events[:6]]
    elif k == "reaction":
        s.reactants = [Species(formula=x.formula.strip(), name=_trim(x.name, 20)) for x in s.reactants[:3]]
        s.products = [Species(formula=x.formula.strip(), name=_trim(x.name, 20)) for x in s.products[:3]]
        s.condition = _trim(s.condition, 20)
    elif k == "atom":
        s.name, s.symbol = _trim(s.name, 20), s.symbol.strip()[:2]
    elif k == "cell":
        s.labels = list(dict.fromkeys(x for x in s.labels if s.cell == "plant" or x not in PLANT_ONLY))[:6]
    elif k == "punnett":
        s.parent1, s.parent2 = (_genotype(g) for g in (s.parent1, s.parent2))
        s.caption = _trim(s.caption, 40)
    elif k == "circuit":
        s.labels = [_trim(t, 16) for t in s.labels[: CIRCUIT_PARTS[s.circuit]]]
    elif k == "wave":
        s.marks = list(dict.fromkeys(x for x in s.marks if x in WAVE_MARKS[s.wave]))[:4]
    elif k == "graph":
        s.points = s.points[:3]
    elif k == "rays":
        s.angle = min(70, max(20, s.angle))
        s.marks = list(dict.fromkeys(x for x in s.marks if x in RAY_MARKS[s.rays]))[:5]
    elif k == "solid":
        s.labels = [_trim(t, 16) for t in s.labels[: SOLID_LABELS[s.solid]]]
        s.caption = _trim(s.caption, 40)
    elif k == "probability":
        s.stage1 = [Outcome(name=_trim(o.name, 14), chance=o.chance.strip()) for o in s.stage1[:3]]
        s.stage2 = [Outcome(name=_trim(o.name, 14), chance=o.chance.strip()) for o in s.stage2[:3]]
    elif k == "table":
        s.columns = [_trim(t, 16) for t in s.columns[:4]]
        s.rows = [[_trim(c, 20) for c in row[: len(s.columns)]] for row in s.rows[:5]]
    elif k == "particles":
        s.states = list(dict.fromkeys(s.states))[:3]
        s.notes = _align([_trim(t, 24) for t in s.notes], len(s.states), "")
    elif k == "pyramid":
        s.levels = [_trim(t, 22) for t in s.levels[:5]]
        s.amounts = _align([_trim(t, 8) for t in s.amounts], len(s.levels), "")
    return s


def _short(items: list[str], limit: int, where: str, what: str) -> None:
    if any(not t.strip() or len(t) > limit for t in items):
        raise ValueError(f"{where}: every {what} must be 1 to {limit} characters")


def _icons(icons: list[str], count: int, where: str) -> None:
    if icons and len(icons) != count:
        raise ValueError(f"{where}: icons must be an empty list or one per item ({count})")


def check_scene(s: SceneBase, where: str) -> None:
    if not s.heading.strip() or len(s.heading) > 50:
        raise ValueError(f"{where}: heading must be 1 to 50 characters")
    if not 60 <= len(s.narration.strip()) <= 450:
        raise ValueError(f"{where}: narration must be 60 to 450 characters")
    k = s.kind
    if k == "bullets":
        if not 2 <= len(s.items) <= 4:
            raise ValueError(f"{where}: bullets needs 2 to 4 items")
        _short(s.items, 60, where, "item")
    elif k == "flow":
        if not 2 <= len(s.steps) <= 5:
            raise ValueError(f"{where}: flow needs 2 to 5 steps")
        _short(s.steps, 25, where, "step")
        _icons(s.icons, len(s.steps), where)
    elif k == "equation":
        if len(s.captions) > 3:
            raise ValueError(f"{where}: equation allows at most 3 captions")
        _short(s.captions, 60, where, "caption") if s.captions else None
        try:
            check_latex(s.equation)
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from None
    elif k == "compare":
        if not (1 <= len(s.left_items) <= 4 and 1 <= len(s.right_items) <= 4):
            raise ValueError(f"{where}: compare needs 1 to 4 items on each side")
        if not s.left_title.strip() or not s.right_title.strip():
            raise ValueError(f"{where}: compare needs both titles")
        _short([*s.left_items, *s.right_items], 60, where, "item")
    elif k == "steps":
        if not 2 <= len(s.lines) <= 5:
            raise ValueError(f"{where}: steps needs 2 to 5 lines")
        for line in s.lines:
            try:
                check_latex(line)
            except ValueError as exc:
                raise ValueError(f"{where}: {exc}") from None
        if s.notes and len(s.notes) != len(s.lines):
            raise ValueError(f"{where}: notes must be an empty list or one per line")
        if any(len(n) > 40 for n in s.notes):
            raise ValueError(f"{where}: every note must be at most 40 characters")
    elif k == "fractions":
        if not 1 <= len(s.fractions) <= 3:
            raise ValueError(f"{where}: fractions needs 1 to 3 fractions")
        for f in s.fractions:
            m = _FRACTION.match(f.strip())
            if not m or not 2 <= int(m[2]) <= 12 or int(m[1]) > int(m[2]):
                raise ValueError(f'{where}: "{f}" is not a fraction like 3/4 with a denominator from 2 to 12')
    elif k == "numberline":
        if not s.start < s.end or s.end - s.start > 10000:
            raise ValueError(f"{where}: numberline needs start below end")
        if not 1 <= len(s.points) <= 6 or any(not s.start <= v <= s.end for v in s.points):
            raise ValueError(f"{where}: numberline needs 1 to 6 points between start and end")
        if s.labels and len(s.labels) != len(s.points):
            raise ValueError(f"{where}: labels must be an empty list or one per point")
        if s.labels:
            _short(s.labels, 12, where, "label")
    elif k == "chart":
        if not 2 <= len(s.labels) <= 6 or len(s.values) != len(s.labels):
            raise ValueError(f"{where}: chart needs 2 to 6 labels and one value per label")
        if any(v < 0 or v != v or v > 1e9 for v in s.values) or max(s.values) <= 0:
            raise ValueError(f"{where}: chart values must be positive numbers")
        _short(s.labels, 14, where, "label")
        if len(s.unit) > 20:
            raise ValueError(f"{where}: unit is over 20 characters")
    elif k == "cycle":
        if not 3 <= len(s.stages) <= 6:
            raise ValueError(f"{where}: cycle needs 3 to 6 stages")
        _short(s.stages, 26, where, "stage")
        _icons(s.icons, len(s.stages), where)
        if not s.center.strip() or len(s.center) > 30:
            raise ValueError(f"{where}: center must be 1 to 30 characters")
    elif k == "diagram":
        if not 2 <= len(s.parts) <= 6:
            raise ValueError(f"{where}: diagram needs 2 to 6 parts")
        _short(s.parts, 40, where, "part")
        _icons(s.icons, len(s.parts), where)
        if not s.center.strip() or len(s.center) > 30:
            raise ValueError(f"{where}: center must be 1 to 30 characters")
    elif k == "forces":
        if not 1 <= len(s.forces) <= 4 or len({f.direction for f in s.forces}) != len(s.forces):
            raise ValueError(f"{where}: forces needs 1 to 4 forces, each in a different direction")
        if any(not 1 <= f.size <= 3 or not f.label.strip() or len(f.label) > 24 for f in s.forces):
            raise ValueError(f"{where}: each force needs a label of at most 24 characters and a size from 1 to 3")
        if not s.object.strip() or len(s.object) > 20:
            raise ValueError(f"{where}: object must be 1 to 20 characters")
    elif k == "shape":
        if len(s.labels) != SHAPE_LABELS[s.shape]:
            raise ValueError(f"{where}: a {s.shape} needs exactly {SHAPE_LABELS[s.shape]} labels")
        _short(s.labels, 16, where, "label")
        if len(s.caption) > 40:
            raise ValueError(f"{where}: caption is over 40 characters")
    elif k == "timeline":
        if not 3 <= len(s.events) <= 6:
            raise ValueError(f"{where}: timeline needs 3 to 6 events")
        _short(s.events, 60, where, "event")
    elif k == "reaction":
        if not (1 <= len(s.reactants) <= 3 and 1 <= len(s.products) <= 3):
            raise ValueError(f"{where}: a reaction needs 1 to 3 reactants and 1 to 3 products")
        for x in (*s.reactants, *s.products):
            if not _FORMULA.match(x.formula) or not x.name.strip() or len(x.name) > 20:
                raise ValueError(f"{where}: \"{x.formula}\" must be a formula like 2H_2 or CO_2 with a name of at most 20 characters")
        if len(s.condition) > 20:
            raise ValueError(f"{where}: condition is over 20 characters")
    elif k == "atom":
        if not 1 <= s.protons <= 20 or not 0 <= s.neutrons <= 40:
            raise ValueError(f"{where}: an atom needs 1 to 20 protons and 0 to 40 neutrons")
        if not s.name.strip() or not 1 <= len(s.symbol) <= 2 or not s.symbol.isalpha():
            raise ValueError(f"{where}: an atom needs a name and a symbol of one or two letters")
    elif k == "cell":
        if not 2 <= len(s.labels) <= 6 or any(x in PLANT_ONLY and s.cell == "animal" for x in s.labels):
            raise ValueError(f"{where}: a cell needs 2 to 6 distinct parts it really has (an animal cell has no cell wall or chloroplast)")
    elif k == "punnett":
        for g in (s.parent1, s.parent2):
            if len(g) != 2 or not g.isalpha():
                raise ValueError(f"{where}: each parent is two letters, like Tt")
        if s.parent1.lower()[0] != s.parent2.lower()[0] or s.parent1.lower()[0] != s.parent1.lower()[1] or s.parent2.lower()[0] != s.parent2.lower()[1]:
            raise ValueError(f"{where}: both parents must carry the same gene, like Tt and Tt")
        if len(s.caption) > 40:
            raise ValueError(f"{where}: caption is over 40 characters")
    elif k == "circuit":
        if len(s.labels) != CIRCUIT_PARTS[s.circuit]:
            raise ValueError(f"{where}: a {s.circuit} circuit needs exactly {CIRCUIT_PARTS[s.circuit]} labels")
        _short(s.labels, 16, where, "label")
    elif k == "wave":
        if not 1 <= len(s.marks) <= 4 or any(x not in WAVE_MARKS[s.wave] for x in s.marks):
            raise ValueError(f"{where}: a {s.wave} wave can mark only {', '.join(WAVE_MARKS[s.wave])}")
    elif k == "rays":
        if not 1 <= len(s.marks) <= 5 or any(x not in RAY_MARKS[s.rays] for x in s.marks):
            raise ValueError(f"{where}: a {s.rays} diagram can mark only {', '.join(RAY_MARKS[s.rays])}")
    elif k == "solid":
        if len(s.labels) != SOLID_LABELS[s.solid]:
            raise ValueError(f"{where}: a {s.solid} needs exactly {SOLID_LABELS[s.solid]} labels")
        _short(s.labels, 16, where, "label")
        if len(s.caption) > 40:
            raise ValueError(f"{where}: caption is over 40 characters")
    elif k == "probability":
        for name, stage in (("stage1", s.stage1), ("stage2", s.stage2)):
            if not stage and name == "stage2":
                continue
            if not 2 <= len(stage) <= 3 or any(not o.name.strip() or len(o.name) > 14 for o in stage):
                raise ValueError(f"{where}: {name} needs 2 or 3 outcomes with names of at most 14 characters")
            try:
                total = sum(Fraction(o.chance) for o in stage)
            except (ValueError, ZeroDivisionError):
                raise ValueError(f"{where}: every chance in {name} must be a fraction like 1/2") from None
            if total != 1 or any(not 0 < Fraction(o.chance) < 1 for o in stage):
                raise ValueError(f"{where}: the chances in {name} must each be between 0 and 1 and add up to 1")
    elif k == "table":
        if not 2 <= len(s.columns) <= 4 or not 2 <= len(s.rows) <= 5 or any(len(r) != len(s.columns) for r in s.rows):
            raise ValueError(f"{where}: a table needs 2 to 4 columns and 2 to 5 rows with one cell per column")
        _short(s.columns, 16, where, "column")
        _short([c for r in s.rows for c in r], 20, where, "cell")
    elif k == "particles":
        if not 1 <= len(s.states) <= 3 or len(set(s.states)) != len(s.states):
            raise ValueError(f"{where}: particles needs 1 to 3 different states")
        if s.notes and len(s.notes) != len(s.states):
            raise ValueError(f"{where}: notes must be an empty list or one per state")
        if any(len(n) > 24 for n in s.notes):
            raise ValueError(f"{where}: every note must be at most 24 characters")
    elif k == "pyramid":
        if not 2 <= len(s.levels) <= 5:
            raise ValueError(f"{where}: a pyramid needs 2 to 5 levels")
        _short(s.levels, 22, where, "level")
        if s.amounts and len(s.amounts) != len(s.levels):
            raise ValueError(f"{where}: amounts must be an empty list or one per level")
    elif k == "graph":
        if abs(s.a) > 20 or abs(s.b) > 20 or s.a == 0:
            raise ValueError(f"{where}: a must not be 0 and a and b must be between -20 and 20")
        lo, hi = GRAPH_DOMAIN[s.graph]
        if len(s.points) > 3 or any(not lo <= x <= hi for x in s.points):
            raise ValueError(f"{where}: mark at most 3 points with x between {lo:g} and {hi:g}")


class ScenePlan(Draft):
    title: str
    scenes: list[Scene] = Field(description="6 to 14 scenes, 2 to 4 minutes of narration in all")

    @model_validator(mode="after")
    def _check(self) -> "ScenePlan":
        if not self.title.strip() or len(self.title) > 70:
            raise ValueError("title must be 1 to 70 characters")
        if not 6 <= len(self.scenes) <= 14:
            raise ValueError("need 6 to 14 scenes")
        for i, s in enumerate(self.scenes):
            if s.kind == "steps" and len(s.lines) == 1:  # one line of working is a formula, not steps
                s = self.scenes[i] = Equation(kind="equation", heading=s.heading, narration=s.narration,
                                              equation=s.lines[0], captions=[n for n in s.notes if n][:1])
            check_scene(coerce_scene(s), f"scene {i + 1}")
        if sum(1 for s in self.scenes if s.kind == "bullets") > 2:
            raise ValueError("use at most 2 bullets scenes; draw the other ideas with a diagram, chart, steps or another visual")
        words = sum(len(s.narration.split()) for s in self.scenes)
        if not 260 <= words <= 700:
            raise ValueError(f"the narration has {words} words; it should be between 260 and 700 (2 to 4 minutes)")
        return self


class Digest(Draft):
    points: list[str] = Field(description="Short factual statements in the order they were taught")

    @model_validator(mode="after")
    def _check(self) -> "Digest":
        if not 3 <= len(self.points) <= 150 or any(not p.strip() or len(p) > 500 for p in self.points):
            raise ValueError("need 3 to 150 points of 1 to 500 characters each")
        return self


class Scores(Draft):
    curriculum_alignment: float
    factual_accuracy: float
    completeness: float
    age_appropriateness: float
    clarity: float
    language_quality: float


class Issue(Draft):
    criterion: Literal["curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness",
                       "clarity", "language_quality"]
    message: str


class ReviewDraft(Draft):
    scores: Scores = Field(description="Each score between 0 and 1")
    issues: list[Issue] = Field(description="Concrete problems to fix, empty if none")

    @model_validator(mode="after")
    def _check(self) -> "ReviewDraft":
        if any(not 0 <= v <= 1 for v in self.scores.model_dump().values()):
            raise ValueError("scores must be between 0 and 1")
        return self
