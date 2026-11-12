"""Limits and text helpers shared by every draft and scene: the LaTeX allowlist, icon names, trimming."""
from __future__ import annotations

import difflib
import re
from pathlib import Path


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


# Icons come from the bundled Tabler Icons set (app/assets/icons). The names are listed in the prompt, not in the
# schema: providers reject a schema that repeats a list this long. A wrong name is corrected to the closest real one.
ICON_NAMES = tuple(sorted(p.stem for p in (Path(__file__).resolve().parents[2] / "assets" / "icons").glob("*.svg")))


Icon = str


def fix_icon(name: str) -> str:
    """A known icon name, the closest one to a near miss, or none."""
    name = name.strip().lower().replace("_", "-").replace(" ", "-")
    if name in ICON_NAMES or name == "none":
        return name
    close = difflib.get_close_matches(name, ICON_NAMES, n=1, cutoff=0.75)
    return close[0] if close else "none"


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


def trim(text: str, limit: int) -> str:
    """Shorten a label to the limit at a word boundary, with an ellipsis."""
    text = plain(text).strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0] if " " in text[: limit - 1] else text[: limit - 1]
    return cut.rstrip(" ,;:-") + "…"


def trim_narration(text: str, limit: int = 450) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
    return cut[: end + 1] if end > 100 else trim(text, limit)


def align(values: list[str], count: int, filler: list[str] | str) -> list[str]:
    """An optional per-item list: empty stays empty, otherwise cut or padded to one entry per item."""
    if not values:
        return []
    out = values[:count]
    while len(out) < count:
        out.append(filler[len(out)] if isinstance(filler, list) else filler)
    return out


def short(items: list[str], limit: int, where: str, what: str) -> None:
    if any(not t.strip() or len(t) > limit for t in items):
        raise ValueError(f"{where}: every {what} must be 1 to {limit} characters")


def check_icons(icons: list[str], count: int, where: str) -> None:
    if icons and len(icons) != count:
        raise ValueError(f"{where}: icons must be an empty list or one per item ({count})")
