<div align="center">

# Content Engine

A standalone FastAPI service that turns a lecture transcript into notes, a quiz, slides, an explanation and a narrated Manim video.

</div>

The web screen for this service is in `../frontend`.

## What it does

`POST /api/v1/jobs` takes a transcript and a list of formats and returns a job id. The job runs in the background; read `GET /api/v1/jobs/{id}` until `status` is `completed`, or follow `GET /api/v1/jobs/{id}/stream`, which sends a `job` event (the same view) each time it changes and closes after the last one.

Every request to `/api/v1/jobs` and `/api/v1/lectures` must carry `X-Mosaic-Teacher: <teacher id>` (letters, digits, `_` and `-`, up to 64); without it the answer is 401. The engine has no sign-in of its own: the web app's proxy and the backend set this header from the signed-in teacher, and each teacher sees only their own jobs and lectures. Someone else's job looks like a missing one (404). A recording saved before owners existed has no owner and is hidden from everyone. For a direct test, send any id, for example `curl -H 'X-Mosaic-Teacher: usr_test' ...`.

The studio can also upload audio to `/api/v1/lectures`. The content engine saves it on shared local storage, calls the separate transcription service, and keeps the original and edited transcripts. Generation starts only when the user presses Create. Lecture-linked results and their generated files are saved with the recording; standalone jobs still expire after 24 hours.

| Format | Result |
|---|---|
| `notes` | `{title, sections[{heading, body_md}]}`: a revision sheet. It answers "what do I need to remember?" |
| `explanation` | the same body shape: a lesson. It answers "why and how does this work?" |
| `quiz` | `{questions[...]}` (mcq, true_false, short_answer) |
| `slides` | a self-study deck: `{deck_title, slides[{title, bullets, explanation, example, question, answer}], pdf_url}`, plus a themed 16:9 PDF |
| `animation` | silent MP4 drawn by Manim (shapes, diagrams, charts, worked steps) |
| `narrated_video` | the same MP4 with a voice-over: Kokoro in English, the speech service (Indic Parler-TTS) in Hindi, Kannada, Telugu and Tamil |

Notes and explanation share one body shape (the contract's `text_body` has only `heading` and `body_md`), so what tells them apart is enforced in the Markdown, which holds in every language. `NotesDraft` must open with key terms (`- **Term**: definition`), keep every bullet to 28 words, and end with 3 to 5 facts to remember; it may not contain paragraphs. `ExplanationDraft` must teach in flowing prose and include an everyday comparison (a `> ` quote), a worked example (a numbered list of 3 or more steps), 2 or 3 common mistakes, and a one-sentence summary. A draft that breaks these rules is sent back to the model with the rule it broke, and the reviewer is told which of the two it is judging. The web app styles them to match: notes as a revision sheet of cards, an explanation as a lesson with a lead, a callout, numbered steps and a closing line.

Each material carries a `review` block (scores, issues, attempts). A second LLM call scores every draft; if a score is below `REVIEW_PASS_SCORE` the draft is regenerated with the reviewer's issues, up to `MAX_REVIEW_ATTEMPTS`. After the last attempt the best draft is returned with `review.passed=false`.

Video files are served from `GET /api/v1/jobs/{id}/files/{animation|narrated_video}.mp4` and a `poster.jpg` frame (supports Range requests). `DELETE /api/v1/jobs/{id}` cancels a running job or discards a finished one.

## How the video is made

The video explains by showing. The narrator says the idea in plain sentences and the screen draws it, so the narration never repeats the words on screen.

1. The LLM plans 6 to 14 scenes (2 to 4 minutes; the word limits are 260 to 700 in English and scaled by speaking rate for Hindi, Kannada, Telugu and Tamil, see `WORDS_PER_SECOND` in `app/generate/prompts.py`). Each scene has a narration and one picture, chosen from 27 scene types. General: `cycle`, `flow`, `diagram` (a subject with labelled parts), `steps` (a worked example, line by line), `equation`, `fractions` (shaded bars or pies), `numberline`, `chart` (bar or line), `forces` (arrows on an object), `shape` (triangle, rectangle, circle with measurements), `timeline`, `compare` and `bullets` (a recap, at most twice). Chemistry: `reaction` (a balanced equation), `atom` (nucleus and electron shells for the first 20 elements) and `molecule` (ball-and-stick: water, carbon dioxide, methane, ammonia, oxygen, hydrogen, nitrogen). Biology: `cell` (plant or animal, with its parts labelled) and `punnett` (a gene cross). Physics: `circuit` (simple, series or parallel, with current flowing) and `wave` (transverse or sound, then travelling). Maths: `graph` (line, parabola, sine or exponential from its numbers, with marked points), `table`, `probability`, `solid`. Physics also has `rays` and `particles`, and biology `pyramid` (an energy pyramid). The model never writes code: it only picks a type and fills its fields, and facts such as electron shells, Punnett boxes and graph values are worked out in `app/render/video/derive.py`.
2. A validator checks every scene against its own type. It repairs what is safe to repair (a label slightly too long, one icon missing, a list too long) and rejects what it cannot (unsafe LaTeX, a narration outside the length limits), telling the model what to fix.
3. The voice speaks each narration; the audio length sets the scene length. Kokoro (English) also reports when every word starts, so the video knows the moment each part of a picture is said. The speech service (the four Indian languages) gives no word times, so the parts of a picture are spread evenly across the narration and the presenter's mouth moves on estimated word times.
4. `app/render/video/cues.py` finds each part's words in the narration (a box labelled "Right Atrium" is cued when the narrator says it; if only "the atria" is said, its head word triggers both atria). Parts the narrator never names are spread evenly between their neighbours, and a silent animation spreads all of them evenly. `app/render/scenes/` (fixed templates, one module per subject) draws each scene with Manim and reveals every part at its cue: it pops in inside a ring while the parts already shown dim, then everything returns to full brightness after a pause. On wide pictures (diagram, cycle, flow, timeline, compare, forces) the camera also moves gently toward the spoken part, only as far as nothing is cut off. An arrow between two parts is drawn once both are shown. Layout, font and text fitting are controlled by us, so text cannot overflow and no model-written code is ever run. Text is set in the web app's fonts: Lexend for titles, Figtree for text and Caveat (handwriting) for labels on pictures. Icons come from the bundled set in `app/assets/icons` (85 icons; the model picks names from the list in its prompt, and a wrong name becomes the closest real one or none).
5. ffmpeg stretches each audio clip with silence to the video length, joins the scenes and levels the voice to -16 LUFS. The audio is MP3 rather than AAC because some editors (VS Code on Linux) cannot decode AAC and play the video silent.

Every scene gets the same finish from `app/render/scenes/stage.py`: a soft gradient backdrop with drifting brand-colour tiles, a mosaic wipe that opens and closes each scene (the closing one matches the next scene's opening, so the cut is invisible), a faint preview of each part before it is spoken so the frame is never empty, a glow and a spark when a part is revealed, pictures enlarged or shrunk to fill the lesson area, and a progress strip along the bottom. The backdrop is vector shapes on purpose: an image in the scene makes every camera move about 30 times slower to render.

The plan is also checked for faults a schema cannot see (`plan_problems` in `generate/pipeline.py`): a graph, fractions, number line, probability or solid picture is rejected unless the subject is maths or the lecture mentions it, and the same picture twice in a row is rejected. So is a narration outside the length limits: 260 to 700 words in English, scaled for the other languages by their speaking rate (`WORDS_PER_SECOND` in `generate/prompts.py`). The model gets the fault and tries again; after the last attempt the best plan is kept with the review warning.

If a scene fails to render it is retried as plain bullets built from its narration. Equations are checked against a LaTeX command allowlist before they reach LaTeX.

## How the slides are made

The slides are a visual walkthrough plus practice, separate from the video, and they do not repeat the notes (what to remember) or the explanation (why and how). Each slide has a layout and shows the structure of one idea: `claim` (a statement and an icon), `flow` (steps), `compare` (two things side by side), `formula` (a rule and its symbols), `example` (given, working, result), `diagram` (a subject and its parts), `timeline`, `table`, `terms` (vocabulary cards) or `check` (a question and its answer). Titles are claims a student could say back, not topic names. The picture-led layouts also carry 2 to 4 facts that add information the picture does not show, a takeaway, and an optional watch-out. A deck has 9 to 18 slides: the prompt asks for about one per 45 words of lecture (`slide_target`), the first slide poses the question, the last says what the student can now do, there are at least 2 check slides and at least 4 different layouts, and no layout appears three times in a row.

A slide that does not fit its page is rejected and the model is asked to shorten it, rather than split. `crowded_slides` renders each slide with WeasyPrint and checks three things: one page, nothing past the right edge, and nothing reaching the progress bar. The same layouts are drawn in the web viewer (`SlideLayouts.tsx`) and in the PDF (`render/slides.py`). Every stored slide still carries the original text fields (bullets, explanation, example, question, answer), filled from its layout, so a viewer that does not know layouts shows something sensible; `layout` and `visual` are the contract's optional additions (P26). Decks stored before layouts existed have neither and are drawn as before.

## Third-party assets

- Icons: [Tabler Icons](https://github.com/tabler/tabler-icons) v3.51.0, MIT licence (`app/assets/icons/LICENSE-tabler-icons.txt`).
- Fonts: Lexend, Figtree and Caveat, SIL Open Font Licence 1.1, used unmodified (licence files beside the fonts in `app/assets/fonts`). Lexend and Figtree are used for the slides PDF and the videos, Caveat for picture labels in the videos.

## Choosing the LLM

Set `LLM_PROVIDER` in `.env` to `gemini`, `groq` or `mock`. `LLM_MAX_RETRIES` (default 5, allowed 0 to 10) sets how often one model call is repeated when the provider is busy or its answer breaks the schema; the waits are 2, 4, 8, 16 and 20 seconds, and every provider uses this one setting. There is no default and no silent fallback: the service will not start if the provider or its key is missing. `mock` returns fixed offline content for development.

Both providers are asked for schema-constrained JSON, and every reply is validated again with pydantic. Invalid replies are retried with the error fed back; rate limits and 5xx errors are retried with backoff (`Retry-After` is honoured). Wrong keys and model names fail at once with a message that names the setting to fix.

Default: `gemini` with `GEMINI_MODEL=gemini-3.5-flash-lite` (chosen by the project owner on 2026-11-29; the table below was measured earlier with `gemini-3.6-flash` as the pick). Every Gemini flash model on the tested key has the same limits (1,048,576 input tokens, 65,536 output tokens), so the choice is about quality and reliability, not context size.

| Video plan for 3 fictional lectures, measured 12 Nov 2026 | Time per plan | Notes |
|---|---|---|
| `gemini-3.6-flash` | 26 to 36 s | all 3 valid, at most 1 retry, fullest narration (291 to 419 words), chose subject scenes every time |
| `gemini-3.5-flash-lite` | 9 to 15 s | all 3 valid, terse narration |
| `gemini-3.1-flash-lite` | 13 to 179 s | all 3 valid, one plan needed 14 retries |
| `gemini-3.5-flash` | 61 s, 174 s, one timeout | unreliable on this key |
| `gemini-3.7-flash`, `gemini-3.8-flash` | not usable | 503 (high demand) or timeout when tested |

Pro and 4.x models returned 429 (quota) on the tested key and the 2.5 models returned 404 (retired for new users). Availability changes: re-check with the model list call before switching.

- Groq's free plan allows 8,000 tokens per minute and 200,000 per day for this model ([Groq rate limits](https://console.groq.com/docs/rate-limits)), so it suits short transcripts and occasional use. Set `LLM_CONCURRENCY=1` on that plan.
- Gemini limits are per project and are not published for these models; check [AI Studio](https://aistudio.google.com/rate-limit). Pick the model from your own key's list.
- Transcripts longer than `DIGEST_ABOVE_CHARS` (12,000) are first condensed once into key points, and every later call uses those points. On a 5,100 character test this cut the text by 60% and kept every fact.

## Run with Docker (recommended)

From the repository root, with `content-engine/.env` filled in (see `.env.example`). For speaker detection or Indian-language transcription, set `HF_TOKEN` in the repository-root `.env` and accept the model terms (see `docs/TRANSCRIPTION-SERVICE.md`):

```bash
mkdir -p exports
docker compose up -d --build
```

Open `http://localhost:3100` for the landing page; the tool itself is at `http://localhost:3100/studio` (change the port with `FRONTEND_PORT`). Stop with `docker compose down`.

- Only the web app is published, on localhost. The engine, the transcription service and the speech service are reachable inside the compose network only.
- Recordings, transcripts and lecture-linked results use named volumes and remain until deleted in the studio. The engine has no sign-in; it relies on the header above and must never be published to the host. Creating materials can send the transcript to the configured AI provider; use fictional recordings while privacy review is open.
- Finished videos and slides are copied to `exports/` in the repository folder and stay until you delete them. Each job gets a folder named `class-<number>-<subject>-<n>`, where `n` starts at 1 and goes up for each earlier folder with the same class and subject (`class-7-science-1`, `class-7-science-2`). Jobs themselves expire after 24 hours.
- The English voice model is built into the image and checked against a pinned checksum, so there is nothing to download by hand. The Hindi, Kannada, Telugu and Tamil voice lives in the speech service, whose model volume is filled on first use (`speech-service/README.md`).
- The frontend and content engine run as normal users with read-only filesystems and memory limits. Each job's record and files live in the `engine-jobs` volume and expire after 24 hours, so a restart keeps finished jobs and fails the interrupted ones as retryable; the rest of the working folder is memory-backed, and lecture data is persisted separately.
- A code-only rebuild takes seconds. Heavy layers (system packages, Python packages, model) are cached.

How the engine image stays small (Docker reports 2.0 GB, down from 3.0 GB, and that now includes the 350 MB voice model):

- Multi-stage build. The compiler and headers needed to build Manim's dependencies never reach the final image.
- Python packages come from `requirements.lock`, pinned with hashes. Regenerate it with `uv pip compile requirements.txt --universal --python-version 3.12 --generate-hashes -o requirements.lock`.
- ffmpeg is built from the signed official source with only the parts this app uses (8 MB instead of about 430 MB from the Debian package).
- LaTeX comes from the official TeX Live installer with only the packages a formula needs (130 MB instead of about 530 MB). It follows TeX Live's current release, so rebuilding later may pick up newer package versions.
- Base images use tags (`python:3.12-slim-trixie`, `node:26-alpine`), not digests, so rebuilding picks up security fixes. Run `docker compose build --pull` now and then.

Two details worth knowing: `/tmp` is mounted with `exec` because the voice engine loads a shared library from there, and bind-mounting `exports/` carries the `z` flag so SELinux hosts (Fedora, RHEL) allow writing to it.

## Run without Docker

System packages: `ffmpeg` (with the MP3 encoder), a LaTeX install that includes the `standalone` class and `dvisvgm`, and the cairo and pango development headers (needed to build Manim). Python 3.12 is required because `kokoro-onnx` does not support 3.13 or later.

```bash
uv venv --python 3.12 .venv
uv pip install -p .venv -r requirements-dev.txt
mkdir -p models && cd models
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
cd .. && cp .env.example .env   # then edit
.venv/bin/uvicorn app.main:app --port 8000
```

Run exactly one worker. Jobs are saved under `JOB_DIR` (default `data/jobs`); recordings, transcripts and lecture-linked results use `LECTURE_DIR` and `STORAGE_PATH`, or `data/lectures` and `data/storage` by default. Start the transcription service separately with the same `STORAGE_PATH`; set `TRANSCRIPTION_SERVICE_URL` if it is not at `http://127.0.0.1:8002`. Finished videos are copied to `EXPORT_DIR` (default `exports/` here).

## Code layout

- `app/main.py`, `config.py`, `errors.py`: start-up, settings and the error format.
- `app/api/`: the HTTP routes and the request schema.
- `app/lectures/`: recording storage, transcription-service coordination, and persisted lecture-linked results.
- `app/jobs/`: the job table, saved to disk (`manager.py`), one job's state (`job.py`), what a job produces (`pipeline.py`) and the numbered export folders (`export.py`).
- `app/llm/`: one client per provider (Gemini, Groq, mock) behind a common base.
- `app/generate/`: the prompts, the generate, review and retry loop, and `models/`, the schemas the model fills in: text, quiz, slides, review and, under `models/scenes/`, one module per subject. Each scene type carries its own repair and check rules.
- `app/render/video/`: the voice (`tts.py`), the cues, the derived facts and the pipeline that renders and joins the scenes.
- `app/render/scenes/`: the Manim drawing code. `entry.py` is the file Manim runs, `engine.py` handles timing, highlights and camera, `stage.py` the backdrop, wipes, previews and progress strip, `kit.py` holds colours, fonts and helpers, and one module per subject holds the templates.
- `app/render/slides.py`: the slides PDF.
- `app/assets/`: fonts, icons and the molecule catalog.
- `tests/` has one folder per package above.

To add a scene type: define its fields and its `repair` and `check` rules in `models/scenes/<subject>.py` and add it to the union in `models/scenes/plan.py`; name its parts in `part_labels` (`render/video/cues.py`) and add any worked-out facts to `derive`; draw it with a `draw_<kind>` method in `render/scenes/<subject>.py`, returning its parts in the same order; describe it in the plan prompt; add one example to `tests/render/test_e2e_render.py`.

## Tests

```bash
.venv/bin/python -m pytest -q                 # fast, no network, no rendering
RUN_E2E=1 .venv/bin/python -m pytest -q       # adds real Kokoro + Manim + ffmpeg renders, including one scene of every type (~2 minutes)
```

The slides tests need `pdfinfo` and `pdftoppm` (the poppler tools).

## Differences from `contracts/`

This app is standalone, so it does not edit `contracts/`. Where it differs:

- `formats` also accepts `animation` and `narrated_video`; their `body` is `{title, scenes, duration_seconds, video_url, poster_url}`.
- It is asynchronous (job id, then polling or a server-sent event stream) instead of an NDJSON stream.
- There is no curriculum retrieval, so every material has `grounded=false`, empty `concept_ids` and `citations`.
- `curriculum_alignment` is scored as fit to the stated grade and subject.
- `revision {previous_body, feedback}` is accepted on a job with exactly one text format: the previous version and the teacher's feedback are put in every generation attempt. There is no `question_count` yet.
- `slides` is a self-study deck, not teacher slides: its body adds `deck_title`, `explanation`, `example`, `question`, `answer` and `pdf_url`, and has no `speaker_notes`. The contract's slides body is now this shape (`contracts/DECISIONS.md` P19).

## Limits and not yet verified

- Videos work in English, Hindi, Kannada, Telugu and Tamil. The narrated video in the last four needs `SPEECH_SERVICE_URL`; without it they are refused and silent videos still work. The cell picture labels its parts in each language with names written by the developer, not checked by a native speaker.
- Transcripts above `MAX_TRANSCRIPT_CHARS` (100,000) are rejected with 413.
- Tested with real Gemini and Groq keys on short transcripts (about 3 minutes of speech). Long lectures were tested only through the condensing step, not for output quality.
