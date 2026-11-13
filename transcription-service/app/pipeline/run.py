"""The job pipeline: decode → ASR → diarize → align → role label → quality. Runs in a worker thread.

Progress bands: decode 0-10, ASR 10-60, diarization 60-85, align 85-90, roles 90-95, quality 95-100.
"""

from __future__ import annotations

import tempfile
import threading
from pathlib import Path
from typing import Any, Callable

from app.config import Settings
from app.diarization.roles import assign_roles, cluster_stats
from app.engines.registry import DIARIZER, ModelRegistry, engine_name_for
from app.errors import JobCancelled, TranscriptionFailed
from app.jobs.store import Job
from app.pipeline.align import AlignOptions, align
from app.pipeline.preprocess import to_wav
from app.pipeline.quality import noisy_segments, overall_confidence, quality_flag
from app.schemas import SubmitRequest, TranscriptionResult, dump
from app.storage import resolve_audio_path


def _check(cancel: threading.Event) -> None:
    if cancel.is_set():
        raise JobCancelled()


def _ready(registry: ModelRegistry, name: str) -> Any:
    if registry.state(name) != "ready":
        raise TranscriptionFailed(f"Model '{name}' is not available.", retryable=True)
    return registry.get(name)


def make_pipeline(settings: Settings, registry: ModelRegistry) -> Callable[[Job, Callable[[int, str], None]], dict]:
    def pipeline(job: Job, report: Callable[[int, str], None]) -> dict:
        req = SubmitRequest(**job.request)
        src = resolve_audio_path(req.audio_path, settings.storage_path)
        if src is None or not src.is_file():
            raise TranscriptionFailed("The audio file is no longer available.")
        engine_name = engine_name_for(req.model, req.engine, settings)
        engine = _ready(registry, engine_name)
        diarizer = _ready(registry, DIARIZER) if req.speaker_detection else None

        with tempfile.TemporaryDirectory(prefix="trj-") as tmp:
            _check(job.cancel)
            report(1, "Decoding audio")
            audio = to_wav(src, Path(tmp) / "audio.wav", settings.max_duration_seconds)

            _check(job.cancel)
            report(10, "Transcribing")

            def asr_progress(fraction: float, message: str) -> None:
                report(10 + int(50 * max(0.0, min(1.0, fraction))), message)

            asr = engine.transcribe(audio.wav_path, req.language, audio.duration_s, asr_progress, job.cancel)

            turns = None
            if diarizer is not None:
                _check(job.cancel)
                report(60, "Detecting speakers")
                turns = diarizer.diarize(audio.wav_path, job.cancel)

            _check(job.cancel)
            report(85, "Aligning speakers")
            aligned = align(
                asr.segments,
                turns,
                AlignOptions(
                    min_run_words=settings.align_min_run_words,
                    min_run_ms=settings.align_min_run_ms,
                    pause_ms=settings.align_pause_ms,
                    max_sentence_words=settings.align_max_sentence_words,
                ),
            )

            roles: dict[str, str] = {}
            if turns:
                report(90, "Labelling speakers")
                roles = assign_roles(cluster_stats(turns, aligned, audio.samples), settings)

            report(95, "Scoring quality")
            segments: list[dict[str, Any]] = []
            for i, seg in enumerate(aligned, start=1):
                start = max(0, int(seg.start_ms))
                item: dict[str, Any] = {
                    "id": i,
                    "text": seg.text,
                    "start_time_ms": start,
                    "end_time_ms": max(start, int(seg.end_ms)),
                    "confidence": round(min(1.0, max(0.0, seg.confidence)), 4),
                }
                if seg.cluster is not None and seg.cluster in roles:
                    item["speaker"] = roles[seg.cluster]
                segments.append(item)

            confidence = overall_confidence(segments)
            metadata: dict[str, Any] = {
                "duration_seconds": round(audio.duration_s, 3),
                "model_used": req.model,
                "engine": engine.name,
                "language": req.language,
                "detected_languages": asr.detected_languages,
                "overall_confidence": confidence,
                "quality_flag": quality_flag(confidence),
                "noisy_segments": noisy_segments(segments, settings),
            }
            if turns is not None:
                metadata["speakers_detected"] = len({t.cluster for t in turns})

            result = TranscriptionResult(
                job_id=job.job_id,
                lecture_id=job.lecture_id,
                transcription={"full_text": " ".join(s["text"] for s in segments), "segments": segments},
                metadata=metadata,
            )
            return dump(result)

    return pipeline
