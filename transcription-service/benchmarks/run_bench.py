"""ASR benchmark runner: runs the real service pipeline on every clip in a samples folder and reports
word error rate, speaker-role accuracy, speed (real-time factor per stage) and peak memory.

Usage (from transcription-service/):
    .venv/bin/python -m benchmarks.run_bench --samples ~/mosaic-bench [--whisper-model large-v3]

The samples folder lives OUTSIDE the repository. Its format is in benchmarks/README.md.
Results are written into the samples folder, not the repo. Paste only the summary table into
docs/ASR-BENCHMARK.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import resource
import shutil
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from app.config import Settings
from app.engines.registry import DIARIZER, ModelRegistry, default_factories, engine_name_for
from app.errors import TranscriptionFailed
from app.jobs.store import Job
from app.pipeline.run import make_pipeline
from benchmarks.scoring import read_speakers, role_scores, word_error_rate

STAGES = [("Decoding", "decode"), ("Transcribing", "asr"), ("Detecting speakers", "diarize"),
          ("Aligning", "post"), ("Labelling", "post"), ("Scoring", "post")]


def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024  # bytes on macOS, KiB on Linux


def load_manifest(samples: Path) -> list[dict[str, str]]:
    path = samples / "manifest.csv"
    if not path.exists():
        sys.exit(f"missing {path} (see benchmarks/README.md)")
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows, start=2):
        for col in ("clip", "model", "language", "reference"):
            if not (row.get(col) or "").strip():
                sys.exit(f"manifest.csv line {i}: column {col!r} is required")
    return rows


def wait_ready(registry: ModelRegistry, names: list[str]) -> dict[str, str]:
    for n in names:
        registry.ensure_loading(n)
    while any(registry.state(n) == "loading" for n in names):
        time.sleep(0.2)
    return {n: registry.state(n) for n in names}


def run_clip(row: dict[str, str], samples: Path, settings: Settings, registry: ModelRegistry, diarize: bool, n: int) -> dict[str, Any]:
    clip = samples / row["clip"]
    ext = clip.suffix.lstrip(".").lower()
    out: dict[str, Any] = {"clip": row["clip"], "model": row["model"], "language": row["language"]}

    # The pipeline reads from <storage>/lectures/..., exactly as in production. Copy (not symlink:
    # the service refuses paths that resolve outside the lectures folder).
    lecture_id = f"bench_{n:03d}"
    target = settings.storage_path / "lectures" / "bench" / f"{lecture_id}.{ext}"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(clip, target)
    request = {
        "lecture_id": lecture_id,
        "audio_path": f"/storage/lectures/bench/{lecture_id}.{ext}",
        "model": row["model"],
        "language": row["language"],
        "speaker_detection": diarize,
    }
    if row.get("engine"):
        request["engine"] = row["engine"]

    marks: dict[str, float] = {}

    def report(progress: int, message: str) -> None:
        for prefix, stage in STAGES:
            if message.startswith(prefix) and stage not in marks:
                marks[stage] = time.monotonic()

    started = time.monotonic()
    try:
        result = make_pipeline(settings, registry)(Job(job_id=f"bench_job_{n}", lecture_id=lecture_id, request=request), report)
    except TranscriptionFailed as exc:
        out["error"] = exc.detail
        return out
    finally:
        target.unlink(missing_ok=True)
    finished = time.monotonic()

    audio_s = result["metadata"]["duration_seconds"]
    order = ["decode", "asr", "diarize", "post"]
    seen = [s for s in order if s in marks]
    stage_s = {s: (marks[seen[i + 1]] if i + 1 < len(seen) else finished) - marks[s] for i, s in enumerate(seen)}
    out.update(
        audio_minutes=round(audio_s / 60, 2),
        seconds={k: round(v, 1) for k, v in stage_s.items()} | {"total": round(finished - started, 1)},
        rtf={k: round(v / audio_s, 3) for k, v in stage_s.items()} | {"total": round((finished - started) / audio_s, 3)},
        engine=result["metadata"].get("engine"),
        overall_confidence=result["metadata"]["overall_confidence"],
        quality_flag=result["metadata"]["quality_flag"],
        speakers_detected=result["metadata"].get("speakers_detected"),
    )

    reference = (samples / row["reference"]).read_text(encoding="utf-8")
    out["wer"] = asdict(word_error_rate(reference, result["transcription"]["full_text"]))
    if diarize and (row.get("speakers") or "").strip():
        out["roles"] = asdict(role_scores(read_speakers(samples / row["speakers"]), result["transcription"]["segments"]))
    out["peak_rss_mb"] = round(peak_rss_mb())
    out["_hypothesis"] = result["transcription"]["full_text"]
    return out


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def summary_table(results: list[dict[str, Any]]) -> str:
    head = ("| Clip | Lang | Engine | Min | WER | S/D/I | Role acc. | Teacher acc. | Student acc. | Speakers "
            "| Coverage | RTF ASR | RTF diar. | RTF total | Peak MB |")
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['clip']} | {r['language']} | – | – | failed: {r['error']} |" + " |" * 10)
            continue
        w, roles, rtf = r["wer"], r.get("roles") or {}, r["rtf"]
        per = roles.get("per_role_accuracy", {})
        lines.append(
            f"| {r['clip']} | {r['language']} | {r['engine']} | {r['audio_minutes']} | {pct(w['wer'])} "
            f"| {w['substitutions']}/{w['deletions']}/{w['insertions']} | {pct(roles.get('accuracy'))} "
            f"| {pct(per.get('teacher'))} | {pct(per.get('student'))} | {r.get('speakers_detected') or 'n/a'} "
            f"| {pct(roles.get('coverage')) if roles else 'n/a'} | {rtf.get('asr', 'n/a')} | {rtf.get('diarize', 'n/a')} "
            f"| {rtf['total']} | {r['peak_rss_mb']} |"
        )
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--samples", type=Path, required=True, help="folder with manifest.csv and the clips (outside git)")
    ap.add_argument("--whisper-model", default=None, help="override WHISPER_MODEL, e.g. small, medium, large-v3")
    ap.add_argument("--indic-engine", default=None, help="override INDIC_ENGINE")
    ap.add_argument("--no-diarization", action="store_true", help="skip speaker detection (faster; no role scores)")
    ap.add_argument("--save-transcripts", action="store_true", help="also save hypothesis text in the results file")
    ap.add_argument("--only", default=None, help="run only clips whose name contains this text")
    args = ap.parse_args()

    samples = args.samples.expanduser().resolve()
    rows = [r for r in load_manifest(samples) if not args.only or args.only in r["clip"]]
    overrides = {k: v for k, v in {"whisper_model": args.whisper_model, "indic_engine": args.indic_engine}.items() if v}

    with tempfile.TemporaryDirectory(prefix="mosaic-bench-") as tmp:
        settings = Settings(storage_path=Path(tmp), job_dir=Path(tmp) / "jobs", **overrides)
        registry = ModelRegistry(default_factories(settings))
        diarize = not args.no_diarization
        needed = sorted({engine_name_for(r["model"], r.get("engine") or None, settings) for r in rows} | ({DIARIZER} if diarize else set()))
        t0 = time.monotonic()
        states = wait_ready(registry, needed)
        load_s = round(time.monotonic() - t0, 1)
        print(f"models: {states} (loaded in {load_s}s)", flush=True)

        results = []
        for n, row in enumerate(rows, start=1):
            print(f"[{n}/{len(rows)}] {row['clip']} ...", flush=True)
            if (state := states.get(engine_name_for(row["model"], row.get("engine") or None, settings))) != "ready":
                results.append({"clip": row["clip"], "language": row["language"], "model": row["model"], "error": f"engine {state}"})
                continue
            if diarize and states.get(DIARIZER) != "ready":
                sys.exit("speaker detection model is not ready (HF_TOKEN?); use --no-diarization to skip it")
            r = run_clip(row, samples, settings, registry, diarize, n)
            if not args.save_transcripts:
                r.pop("_hypothesis", None)
            results.append(r)
            print("   ", {k: r[k] for k in ("wer", "rtf") if k in r} if "error" not in r else r["error"], flush=True)

    run = {
        "when": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "machine": {"platform": platform.platform(), "processor": platform.processor(), "cpu_count": os.cpu_count()},
        "settings": {"whisper_model": settings.whisper_model, "indic_engine": settings.indic_engine,
                     "diarization_model": settings.diarization_model if diarize else None, "cpu_threads": settings.cpu_threads},
        "model_load_seconds": load_s,
        "results": results,
    }
    out_path = samples / f"results-{time.strftime('%Y%m%d-%H%M%S')}.json"
    out_path.write_text(json.dumps(run, indent=2, ensure_ascii=False))
    print("\n" + summary_table(results))
    print(f"\nmachine: {run['machine']['platform']}, {run['machine']['cpu_count']} CPUs; whisper={settings.whisper_model}")
    print(f"saved {out_path}")


if __name__ == "__main__":
    main()
