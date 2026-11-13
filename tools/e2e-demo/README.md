# End-to-end demo: lecture audio → transcript → materials

> **Dev-only.** This folder joins the two services that already exist so the whole lecture flow can be
> shown before the Backend is built. It is **not** the contracted pipeline. The `/api/demo/*` routes are
> not in `contracts/`, and nothing else should depend on them. Delete this folder once Backend
> `POST /api/v1/lectures/{id}/process` and the real frontend flow are in place.

```
Browser ──> web (Next.js, :3200) ──/api/*──> bridge (FastAPI, :8090) ──> transcription-service :8002
                                                 │  writes audio to $STORAGE_PATH/lectures/...
                                                 └──> content-engine :8000 (/api/v1/jobs)
```

1. **Upload.** The bridge saves the audio to `$STORAGE_PATH/lectures/tch_demo/{lecture_id}.{ext}` and calls
   `POST /api/v1/transcribe` with the contract path `/storage/lectures/...`.
2. **Transcribe.** The bridge polls the job and stores the transcript (segments, speakers, quality flag).
3. **Review.** The teacher reads the transcript and can edit it. Nothing is generated until they confirm
   (same as decision 5.1).
4. **Generate.** The bridge sends the effective text (the edit if there is one, otherwise `full_text`) to
   content-engine `POST /api/v1/jobs` and polls the job.
5. **Read.** The UI shows each material with its AI review scores, and serves the slide PDF and videos
   through the bridge.

Lectures live **in the bridge's memory** and are gone when it restarts. Use **fictional or self-recorded
audio only**: no real student or teacher recordings (AGENTS.md 3.5). The bridge never logs transcript
text or audio paths.

## Run it

You need four terminals. `STORAGE_PATH` **must be the same folder** for the transcription service and the
bridge.

```bash
export DEMO_STORAGE="$PWD/tools/e2e-demo/.data/storage"   # from the repository root; git-ignored
```

**1. Transcription service** (see `docs/TRANSCRIPTION-SERVICE.md` for setup and `HF_TOKEN`):

```bash
cd transcription-service
STORAGE_PATH="$DEMO_STORAGE" JOB_DIR=/tmp/mosaic-transcription-jobs .venv/bin/uvicorn app.main:app --port 8002
```

`WHISPER_MODEL=base` speeds things up for a quick demo.

**2. Content engine** (see `content-engine/README.md`; set `LLM_PROVIDER` and the key in `content-engine/.env`):

```bash
cd content-engine
.venv/bin/uvicorn app.main:app --port 8000
```

On macOS the engine needs Pango for the slide PDFs (`brew install pango cairo`). If it then fails with
"cannot load library 'libgobject-2.0-0'", Python is not finding Homebrew's libraries. Start it with:

```bash
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib .venv/bin/uvicorn app.main:app --port 8000
```

`LLM_PROVIDER=mock` gives canned content without an API key. It is enough to check the wiring, but the text
will not match your lecture. The animation and narrated-video formats also need manim, whose `pycairo`
build needs `brew install pkg-config`. Narrated video also needs the Kokoro voice files in
`content-engine/models/`, which is git-ignored. The download commands are in `content-engine/README.md`, and
the checksums are pinned in `content-engine/Dockerfile`. When they are found, the engine's `/api/v1/health`
shows `"kokoro_files": true`.

**3. Bridge:**

```bash
cd tools/e2e-demo/bridge
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
STORAGE_PATH="$DEMO_STORAGE" .venv/bin/uvicorn app.main:app --port 8090
```

**4. Web:**

```bash
cd tools/e2e-demo/web
npm install && npm run dev -- --port 3200
```

Open http://localhost:3200. The two dots in the top bar show whether the bridge can reach each service.

### Settings (bridge environment variables)

| Variable | Default |
|---|---|
| `TRANSCRIPTION_SERVICE_URL` | `http://localhost:8002` |
| `CONTENT_ENGINE_URL` | `http://localhost:8000` |
| `STORAGE_PATH` | `tools/e2e-demo/.data/storage` |
| `DEMO_TEACHER_ID` | `tch_demo` |
| `MAX_TRANSCRIPT_CHARS` | `100000` (keep in step with content-engine) |

The web app reads `BRIDGE_URL` (default `http://127.0.0.1:8090`).

## Tests

```bash
cd tools/e2e-demo/bridge && .venv/bin/python -m pytest
cd tools/e2e-demo/web && npm run lint && npm run build
```

The bridge tests replace both services with fakes (`httpx.MockTransport`) and replay
`contracts/fixtures/transcription/result.json`. They check the exact request bodies sent to each
service.

## Known limits

- Speaker labels are shown in the review screen only. content-engine takes plain text, so they do not reach
  generation.
- content-engine is not yet the contracted `ai-service` (`/generate/lecture-materials`, NDJSON stream,
  `slides_body` shape, 5 attempts, 400k characters). The demo uses content-engine's own `/api/v1/jobs` API.
- Large uploads go through the Next.js rewrite. The 200 MB proxy behaviour is still Member E's open spike;
  short clips are fine.
- State is in memory with one process and no auth. It is not for anything but local demos.
