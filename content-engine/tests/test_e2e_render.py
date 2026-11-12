"""Real Kokoro + Manim + ffmpeg. Slow (about 30 s), so it only runs with RUN_E2E=1."""
from __future__ import annotations

import os
import subprocess

import pytest

from app.generate.models import ScenePlan
from app.llm.mock import _REPLIES
from app.render.tts import Narrator
from app.render.video import render_video

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="set RUN_E2E=1 to run")


def probe(path, entries: str) -> list[float]:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entries, "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.split()
    return [float(x) for x in out]


async def test_real_render_is_in_sync(settings, tmp_path):
    plan = ScenePlan.model_validate(_REPLIES["ScenePlan"])
    narrator = Narrator(settings.kokoro_model_path, settings.kokoro_voices_path, "af_heart", 1.0)

    async def stage(_): pass

    result = await render_video(plan, narrator, tmp_path, settings, stage)
    assert result["animation"].stat().st_size > 10_000
    assert result["poster"].read_bytes()[:3] == b"\xff\xd8\xff"  # a real JPEG
    video = probe(result["narrated_video"], "stream=duration")  # video then audio stream
    assert len(video) == 2 and abs(video[0] - video[1]) < 0.1
    assert abs(result["duration_seconds"] - video[0]) < 0.2
    loudness = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(result["narrated_video"]), "-af", "volumedetect",
                               "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    mean = float(loudness.split("mean_volume:")[1].split("dB")[0])
    peak = float(loudness.split("max_volume:")[1].split("dB")[0])
    assert mean > -22 and peak < -0.5, f"narration not audible or clipped: mean {mean} dB, peak {peak} dB"
    codecs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0",
                             str(result["narrated_video"])], capture_output=True, text=True).stdout.split()
    assert codecs == ["h264", "mp3"]  # MP3 audio plays everywhere, including editors that cannot decode AAC
    silent = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0",
                             str(result["animation"])], capture_output=True, text=True).stdout.split()
    assert silent == ["video"]  # the animation is the silent variant, on purpose
    spoken = sum(probe(tmp_path / f"scene{i}.wav", "format=duration")[0] for i in range(4))
    assert video[0] > spoken  # every scene is at least as long as its narration
