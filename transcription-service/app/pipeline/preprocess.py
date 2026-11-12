"""Decode any accepted format to 16 kHz mono 16-bit WAV with ffmpeg and enforce the 90-minute limit.

The source file on the shared volume is only read, never modified or deleted.
"""

from __future__ import annotations

import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.errors import TranscriptionFailed

SAMPLE_RATE = 16_000


@dataclass
class PreparedAudio:
    wav_path: Path
    duration_s: float
    samples: np.ndarray  # int16 mono at SAMPLE_RATE; used for loudness features


def to_wav(src: Path, dst: Path, max_duration_s: int) -> PreparedAudio:
    # Decode at most one second past the limit, so an over-long file is caught without decoding all
    # of it. Browser webm often has no duration in its header, so the decoded length is the authority.
    cmd = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src),
        "-t", str(max_duration_s + 1),
        "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
        str(dst),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=30 * 60, check=False)
    except subprocess.TimeoutExpired as exc:
        raise TranscriptionFailed("The audio took too long to decode.") from exc
    if proc.returncode != 0 or not dst.exists():
        raise TranscriptionFailed("The audio could not be decoded.")

    samples = read_wav(dst)
    duration_s = len(samples) / SAMPLE_RATE
    if duration_s > max_duration_s:
        raise TranscriptionFailed(f"The audio is longer than {max_duration_s // 60} minutes.")
    if duration_s == 0:
        raise TranscriptionFailed("The audio contains no sound.")
    return PreparedAudio(dst, duration_s, samples)


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise TranscriptionFailed("The audio could not be decoded.")
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def rms(samples: np.ndarray, start_ms: int, end_ms: int) -> float:
    a = max(0, start_ms * SAMPLE_RATE // 1000)
    b = min(len(samples), end_ms * SAMPLE_RATE // 1000)
    if b <= a:
        return 0.0
    chunk = samples[a:b].astype(np.float32)
    return float(np.sqrt(np.mean(chunk * chunk)))
