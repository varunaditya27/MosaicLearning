"""Map contract audio paths (/storage/lectures/...) onto the mounted shared volume. Read-only."""

from __future__ import annotations

from pathlib import Path

CONTRACT_ROOT = "/storage/"


def resolve_audio_path(audio_path: str, storage_path: Path) -> Path | None:
    """Return the real file path, or None if it escapes <storage>/lectures (e.g. via '..')."""
    relative = audio_path.removeprefix(CONTRACT_ROOT)
    lectures = (storage_path / "lectures").resolve()
    candidate = (storage_path / relative).resolve()
    if not candidate.is_relative_to(lectures):
        return None
    return candidate
