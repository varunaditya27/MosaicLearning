from __future__ import annotations

import json
import logging
import os
import re
import shutil
from pathlib import Path
from typing import Any

from app.errors import AppError

log = logging.getLogger(__name__)


class LectureStore:
    def __init__(self, root: Path, storage: Path) -> None:
        self.root = root
        self.audio = storage / "lectures" / "local"
        self.records: dict[str, dict[str, Any]] = {}

    def start(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.audio.mkdir(parents=True, exist_ok=True, mode=0o700)
        for path in self.root.glob("*.json"):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                if record["id"] != path.stem or not re.fullmatch(r"lec_[0-9a-f]{32}", record["id"]):
                    raise ValueError("Invalid record id")
                if not re.fullmatch(rf"{record['id']}\.(mp3|m4a|wav|ogg|flac|webm)", record["audio_name"]):
                    raise ValueError("Invalid audio name")
                if record["status"] not in ("transcribing", "transcribed", "failed"):
                    raise ValueError("Invalid status")
                for key in ("title", "model", "language", "created_at"):
                    if not isinstance(record[key], str):
                        raise ValueError("Invalid record field")
                self.records[record["id"]] = record
            except (OSError, ValueError, KeyError, TypeError):
                log.error("Could not read a lecture record")

    def get(self, lecture_id: str, owner: str) -> dict[str, Any]:
        """A lecture saved before owners existed has none, so it matches nobody and stays hidden."""
        record = self.records.get(lecture_id)
        if record is None or record.get("owner") != owner:
            raise AppError(404, "not_found", "Lecture not found")
        return record

    def save(self, record: dict[str, Any]) -> None:
        path = self.root / f"{record['id']}.json"
        temp = path.with_suffix(".tmp")
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(record, out, ensure_ascii=False)
                out.flush()
                os.fsync(out.fileno())
            os.replace(temp, path)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
        self.records[record["id"]] = record

    def remove(self, record: dict[str, Any]) -> None:
        audio = self.audio / record["audio_name"]
        audio.unlink(missing_ok=True)
        files = self.root / record["id"]
        if files.exists():
            shutil.rmtree(files)
        (self.root / f"{record['id']}.json").unlink(missing_ok=True)
        self.records.pop(record["id"], None)
