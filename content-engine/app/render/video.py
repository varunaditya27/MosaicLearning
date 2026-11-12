from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

from app.config import Settings
from app.errors import AppError
from app.generate.models import Scene, ScenePlan
from app.render.tts import Narrator

log = logging.getLogger(__name__)

SCENE_SCRIPT = Path(__file__).with_name("manim_scene.py")
_render_slot = asyncio.Semaphore(1)  # rendering is CPU heavy: one scene at a time across all jobs
_FADE_AND_PAUSE = 0.8  # seconds added after the narration so the scene can fade out


async def _run(cmd: list[str], timeout: float, env: dict[str, str] | None = None) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE, env=env)
    try:
        _, err = await asyncio.wait_for(proc.communicate(), timeout)
    except BaseException:  # timeout or job cancelled: never leave the child running
        if proc.returncode is None:
            proc.kill()
        await proc.wait()
        raise
    return proc.returncode, err.decode(errors="replace")[-400:]


def _minimal_env(scene_file: Path) -> dict[str, str]:
    # Rendering must not see API keys, so pass only what Manim, LaTeX and fonts need.
    keep = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "TMPDIR", "FONTCONFIG_PATH") if k in os.environ}
    return {**keep, "SCENE_FILE": str(scene_file)}


def _fallback(scene: Scene) -> Scene:
    """A plain-text version of a scene, used when its fancy visual fails to render."""
    sentences = [s.strip() for s in scene.narration.replace("!", ".").replace("?", ".").split(".") if s.strip()]
    items = [s[:90] for s in sentences[:5]] or [scene.heading]
    if len(items) < 2:
        items.append(scene.heading)
    return Scene(heading=scene.heading, narration=scene.narration, kind="bullets", items=items, equation="",
                 left_title="", left_items=[], right_title="", right_items=[])


async def _render_scene(scene: Scene, hold: float, index: int, total: int, work: Path,
                        settings: Settings) -> Path:
    name = f"scene{index}"
    spec = work / f"{name}.json"
    spec.write_text(json.dumps({"scene": scene.model_dump(), "hold": hold, "index": index, "total": total}))
    media = work / f"media_{name}"
    cmd = [sys.executable, "-m", "manim", "render", str(SCENE_SCRIPT), "Explainer", "-r", "1280,720",
           "--fps", "30", "--media_dir", str(media), "-o", name, "--disable_caching", "-v", "ERROR"]
    async with _render_slot:
        try:
            code, err = await _run(cmd, settings.render_timeout_seconds, _minimal_env(spec))
        except asyncio.TimeoutError:
            code, err = -1, "timed out"
    found = sorted(media.glob(f"videos/**/{name}.mp4"))
    if code != 0 or not found:
        raise RuntimeError(f"manim failed for scene {index}: code {code}: {err}")
    return found[0]


async def _ffmpeg(args: list[str]) -> None:
    code, err = await _run(["ffmpeg", "-y", "-v", "error", *args], 300)
    if code != 0:
        raise AppError(502, "generation_failed", "Video assembly failed", f"ffmpeg: {err}"[:300], retryable=True)


async def _duration(path: Path) -> float:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    out, _ = await proc.communicate()
    return float(out.decode().strip())


async def _concat(parts: list[Path], out: Path, normalise_audio: bool = False) -> None:
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    # Kokoro speech is quiet (mean about -25 dB), so the final narration is brought to broadcast level
    # (EBU R128: -16 LUFS, true peak -1.5 dB) once over the whole video.
    # The audio is MP3, not AAC: some Electron builds (VS Code on Linux) cannot decode AAC and play the video silent.
    codecs = (["-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "160k"]
              if normalise_audio else ["-c", "copy"])
    await _ffmpeg(["-f", "concat", "-safe", "0", "-i", str(listing), *codecs, "-movflags", "+faststart", str(out)])


async def render_video(plan: ScenePlan, narrator: Narrator | None, work: Path, settings: Settings,
                       on_stage) -> dict:
    """Render the plan to work/animation.mp4 (silent), work/poster.jpg and, if a narrator is given, work/narrated_video.mp4.

    Each scene lasts as long as its narration, so picture and voice stay in sync by construction.
    """
    work.mkdir(parents=True, exist_ok=True)
    total = len(plan.scenes)
    holds: list[float] = []
    wavs: list[Path] = []
    await on_stage("narrating" if narrator else "planning_timing")
    for i, scene in enumerate(plan.scenes):
        if narrator:
            wav = work / f"scene{i}.wav"
            seconds = await narrator.synthesize(scene.narration, wav)
            wavs.append(wav)
        else:
            seconds = len(scene.narration.split()) / 2.6  # about 155 words a minute
        holds.append(max(3.0, seconds + _FADE_AND_PAUSE))

    silent: list[Path] = []
    await on_stage("rendering")
    for i, scene in enumerate(plan.scenes):
        try:
            silent.append(await _render_scene(scene, holds[i], i, total, work, settings))
        except RuntimeError as first:
            log.warning("scene %d failed (%s); retrying as plain bullets", i, str(first)[:200])
            try:
                silent.append(await _render_scene(_fallback(scene), holds[i], i, total, work, settings))
            except RuntimeError as second:
                raise AppError(502, "generation_failed", "Animation render failed",
                               f"Scene {i + 1} could not be rendered.", retryable=True) from second

    await on_stage("assembling")
    result: dict = {"scenes": [{"heading": s.heading, "narration": s.narration} for s in plan.scenes]}
    animation = work / "animation.mp4"
    await _concat(silent, animation)
    result["animation"] = animation
    poster = work / "poster.jpg"  # first scene once fully drawn, just before its fade-out
    await _ffmpeg(["-ss", f"{max(0.5, holds[0] - 0.6):.2f}", "-i", str(animation), "-frames:v", "1",
                   "-update", "1", "-q:v", "3", str(poster)])
    result["poster"] = poster
    result["duration_seconds"] = round(await _duration(animation), 2)
    if narrator:
        voiced: list[Path] = []
        for i, (clip, wav) in enumerate(zip(silent, wavs)):
            out = work / f"voiced{i}.mp4"
            # apad + -shortest: the audio is stretched with silence to exactly the video length.
            await _ffmpeg(["-i", str(clip), "-i", str(wav), "-filter_complex", "[1:a]aresample=44100,apad[a]",
                           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "libmp3lame", "-b:a", "192k",
                           "-shortest", str(out)])
            voiced.append(out)
        narrated = work / "narrated_video.mp4"
        await _concat(voiced, narrated, normalise_audio=True)
        result["narrated_video"] = narrated
    return result
