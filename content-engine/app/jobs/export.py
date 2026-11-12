"""Keep a copy of the finished files where the user can find them, outside the job's lifetime."""
from __future__ import annotations

import asyncio
import logging
import re
import shutil
from pathlib import Path

from app.jobs.job import Job

log = logging.getLogger(__name__)


def _copy(export_dir: Path, stem: str, files: dict[str, Path]) -> None:
    taken = [int(m.group(1)) for p in export_dir.glob(f"{stem}-*") if (m := re.fullmatch(rf"{re.escape(stem)}-(\d+)", p.name))]
    number = max(taken, default=0) + 1
    while True:  # creating the folder claims the number, so two jobs finishing together cannot share one
        folder = export_dir / f"{stem}-{number}"
        try:
            folder.mkdir()
            break
        except FileExistsError:
            number += 1
    for path in files.values():
        shutil.copy2(path, folder / path.name)


async def export_files(export_dir: Path, job: Job, files: dict[str, Path]) -> None:
    """Copy `files` into export_dir/class-<grade>-<subject>-<n>. A failure here never fails the job."""
    stem = f"class-{job.request.grade}-{job.request.subject}"
    try:
        await asyncio.to_thread(_copy, export_dir, stem, files)
        log.info("job %s: files saved to the export folder", job.id)
    except OSError as exc:
        log.warning("job %s: could not save files to the export folder: %s", job.id, exc)
