<div align="center">

# Content Engine

A standalone FastAPI service that turns a lecture transcript into notes, a quiz, slides, an explanation and a narrated Manim video.

</div>

The web screen for this service is in `../frontend`.

## What it does

`POST /api/v1/jobs` takes a transcript and a list of formats and returns a job id. The job runs in the background; poll `GET /api/v1/jobs/{id}` until `status` is `completed`.

| Format | Result |
|---|---|
| `explanation`, `notes` | `{title, sections[{heading, body_md}]}` |
| `quiz` | `{questions[...]}` (mcq, true_false, short_answer) |
| `slides` | `{slides[{title, bullets, speaker_notes}]}` |
| `animation` | silent MP4 drawn by Manim |
| `narrated_video` | the same MP4 with a Kokoro voice-over (English) |

Each material carries a `review` block (scores, issues, attempts). A second LLM call scores every draft; if a score is below `REVIEW_PASS_SCORE` the draft is regenerated with the reviewer's issues, up to `MAX_REVIEW_ATTEMPTS`. After the last attempt the best draft is returned with `review.passed=false`.

Video files are served from `GET /api/v1/jobs/{id}/files/{animation|narrated_video}.mp4` and a `poster.jpg` frame (supports Range requests). `DELETE /api/v1/jobs/{id}` cancels a running job or discards a finished one.

## How the video is made

1. The LLM returns a **scene plan** (3 to 8 scenes). Each scene has a narration and one visual kind: `bullets`, `flow`, `equation` or `compare`. The model never writes code.
2. Kokoro speaks each narration; the audio length sets the scene length.
3. `app/render/manim_scene.py` (fixed templates) draws each scene with Manim. Layout, font and text fitting are controlled by us, so text cannot overflow and no model-written code is ever run.
4. ffmpeg stretches each audio clip with silence to the video length, joins the scenes and levels the voice to -16 LUFS. The audio is MP3 rather than AAC because some editors (VS Code on Linux) cannot decode AAC and play the video silent.

If a scene fails to render it is retried as plain bullets built from its narration. Equations are checked against a LaTeX command allowlist before they reach LaTeX.

## Choosing the LLM

Set `LLM_PROVIDER` in `.env` to `gemini`, `groq` or `mock`. There is no default and no silent fallback: the service will not start if the provider or its key is missing. `mock` returns fixed offline content for development.

Both providers are asked for schema-constrained JSON, and every reply is validated again with pydantic. Invalid replies are retried with the error fed back; rate limits and 5xx errors are retried with backoff (`Retry-After` is honoured). Wrong keys and model names fail at once with a message that names the setting to fix.

Recommended: `gemini` with `GEMINI_MODEL=gemini-3.1-flash-lite`.

| Measured on 12 Nov 2026, 527-word fictional classroom conversation, all six outputs | Time | Notes |
|---|---|---|
| Gemini `gemini-3.1-flash-lite` | 63 to 72 s | every output passed review on the first try |
| Groq `openai/gpt-oss-120b`, free plan | 193 s | 11 waits on rate limits; richer quiz, stricter review |

- Groq's free plan allows 8,000 tokens per minute and 200,000 per day for this model ([Groq rate limits](https://console.groq.com/docs/rate-limits)), so it suits short transcripts and occasional use. Set `LLM_CONCURRENCY=1` on that plan.
- Gemini limits are per project and are not published for these models; check [AI Studio](https://aistudio.google.com/rate-limit). On the tested key the 2.5 models returned 404, the Pro and 4.x models returned 429, and 3.7, 3.8 and 3.5 flash returned 503 or timed out. Pick the model from your own key's list.
- Transcripts longer than `DIGEST_ABOVE_CHARS` (12,000) are first condensed once into key points, and every later call uses those points. On a 5,100 character test this cut the text by 60% and kept every fact.

## Setup

System packages: `ffmpeg`, a LaTeX install that includes the `standalone` class and `dvisvgm`, and the cairo and pango development headers (needed to build Manim). Python 3.12 is required because `kokoro-onnx` does not support 3.13 or later.

```bash
uv venv --python 3.12 .venv
uv pip install -p .venv -r requirements.txt
mkdir -p models && cd models
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
cd .. && cp .env.example .env   # then edit
.venv/bin/uvicorn app.main:app --port 8000
```

Run exactly one worker: jobs live in the process's memory and are forgotten on restart.

Docker: `docker build -t mosaic-content-engine .`, then run with `--env-file .env -v $PWD/models:/app/models:ro,z -p 8000:8000`. The `z` flag is needed on hosts with SELinux (Fedora, RHEL); without it the container cannot read the model files.

## Tests

```bash
.venv/bin/python -m pytest -q                 # fast, no network, no rendering
RUN_E2E=1 .venv/bin/python -m pytest -q       # adds one real Kokoro + Manim + ffmpeg render (~30 s)
```

## Differences from `contracts/`

This app is standalone, so it does not edit `contracts/`. Where it differs:

- `formats` also accepts `animation` and `narrated_video`; their `body` is `{title, scenes, duration_seconds, video_url, poster_url}`.
- It is asynchronous (job id and polling) instead of an NDJSON stream.
- There is no curriculum retrieval, so every material has `grounded=false`, empty `concept_ids` and `citations`.
- `curriculum_alignment` is scored as fit to the stated grade and subject.
- No `revision` block and no `question_count` yet.

## Limits and not yet verified

- Video is English-only for now (Kokoro voice and on-screen fonts). Other output languages work for text formats.
- Transcripts above `MAX_TRANSCRIPT_CHARS` (100,000) are rejected with 413.
- Tested with real Gemini and Groq keys on short transcripts (about 3 minutes of speech). Long lectures were tested only through the condensing step, not for output quality.
