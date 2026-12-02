"""Pure text and audio helpers, kept apart from the model so they run without torch."""
from __future__ import annotations

import re

import numpy as np

from app.errors import AppError

# One voice per language, the ones the model card recommends. Parler has no volume setting and its level varies between
# generations, so every sentence is brought to the same loudness here; the video's final loudness step does the rest.
SPEAKERS = {"hi": "Divya", "kn": "Anu", "te": "Lalitha", "ta": "Jaya"}
DESCRIPTION = ("{speaker}'s voice is clear and steady, at a moderate pace, with a very close recording that has no "
               "background noise. very clear audio")
MAX_CHUNK = 300  # characters: one generation tops out near 30 seconds of speech, so a long sentence is cut at a comma or space
PAUSE_SECONDS = 0.3
TARGET_RMS = 0.08

_SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")


def chunks(text: str) -> list[str]:
    """The text as pieces the model can speak in one go: sentences, and long sentences cut at a comma or a space."""
    out: list[str] = []
    for sentence in _SENTENCE_END.split(" ".join(text.split())):
        sentence = sentence.strip()
        while len(sentence) > MAX_CHUNK:
            cut = sentence.rfind(",", 0, MAX_CHUNK)
            if cut < MAX_CHUNK // 2:
                cut = sentence.rfind(" ", 0, MAX_CHUNK)
            if cut <= 0:
                cut = MAX_CHUNK
            out.append(sentence[:cut].strip(" ,"))
            sentence = sentence[cut:].strip(" ,")
        if sentence:
            out.append(sentence)
    return out


def level(samples: np.ndarray) -> np.ndarray:
    """Scale to the target loudness, and down again if that would clip."""
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64)))) if len(samples) else 0.0
    if rms < 1e-4:
        raise AppError(502, "generation_failed", "Narration came out silent", retryable=True)
    scaled = samples * (TARGET_RMS / rms)
    peak = float(np.abs(scaled).max())
    return scaled * (0.95 / peak) if peak > 0.95 else scaled


def join(pieces: list[np.ndarray], rate: int) -> np.ndarray:
    pause = np.zeros(int(PAUSE_SECONDS * rate), dtype=np.float32)
    parts: list[np.ndarray] = []
    for piece in pieces:
        parts += [piece.astype(np.float32), pause]
    return np.concatenate(parts[:-1])
