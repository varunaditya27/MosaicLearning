<div align="center">

# Directory structure

Where every file goes: one layout, followed by everyone. Status: draft.

</div>

> Status. Most paths below exist. `docs/ASR-BENCHMARK.md` is planned and does not exist yet. Paths in a unit's own documents, such as `app/config.py` in the backend document, are relative to that unit's directory.

The layout is derived from `docs/TEAM-SPLIT.md` (ownership) and the decisions in `contracts/DECISIONS.md`. Each owner reviews their own unit's section before it is binding. Tool and library choices that are not decided yet are marked as owner decides. If a rule here is wrong, say so; do not work around it (see `AGENTS.md`).

## 1. Principles

1. One deployable per top-level directory. `backend/`, `ai-service/`, `transcription-service/` and
   `frontend/` each build and run on their own, with their own `Dockerfile`, dependency file and tests.
2. No shared code between services. There is no common Python package and no cross-service import. The
   only thing services share is `contracts/` (specs, schemas, fixtures), and no service reads `contracts/`
   at runtime.
3. Ownership follows the tree. Every directory has exactly one owner (`CODEOWNERS`). Where a service
   has two owners, they own disjoint subdirectories.
4. Thin edges, logic in the middle. HTTP handlers only validate, call a service function and shape the
   response. Business logic never lives in a route handler.
5. Dependencies point inward. Within a service the import direction is fixed (Section 8). Nothing
   imports "up".
6. Configuration comes from the environment. One settings module per service reads environment
   variables. Nothing else reads `os.environ`. No secrets or environment-specific values in code.
7. Tests live next to their unit, in that unit's `tests/`, and mirror the `app/` layout.

## 2. Repository root

| Path | What it holds |
|---|---|
| `AGENTS.md` | rules for people and AI agents (shared) |
| `CLAUDE.md` | one line: @AGENTS.md |
| `CODEOWNERS` | who owns which path |
| `README.md` | project overview, status and links to every document |
| `ARCHITECTURE.md` | system design and decisions |
| `docker-compose.yml` | runs every service, the three data stores and the web app; Member A |
| `.env.example` | the variables Compose reads from the root (the Hugging Face token, the web app port, the development database), no secrets; Member A. The content engine and the AI service keep their own `.env.example` beside them |
| `.gitignore` | files git ignores |
| `LICENSE` | the MIT licence |
| `CONTRIBUTING.md` | how to propose a change |
| `SECURITY.md` | how to report a vulnerability |
| `assets/brand/` | the brand banner, mark and footer |
| `exports/` | videos and PDFs the content engine saves; created at runtime and git-ignored |
| `tools/` | `backup.sh`, which saves the database and the uploaded files |
| `content-engine/` | the content engine (the studio's material and videos, lecture audio and transcripts); the group owns it; see its README |
| `speech-service/` | narration in Hindi, Kannada, Telugu and Tamil; the group owns it; Section 6b |
| `contracts/` | API contracts. Member A owns; see contracts/README.md |
| `docs/` | shared documentation (Section 3) |
| `backend/` | Member A: Section 4 |
| `ai-service/` | Members B + C, Section 5 |
| `transcription-service/` | Member D: Section 6 |
| `frontend/` | Member E: Section 7 |
| `data/` | Member C: Section 9 |

Not committed, created at runtime or locally: `.env`, `storage/` (shared audio volume), `chroma_db/`.
`.gitignore` already blocks them.

Root-level rules:
- No code at the repository root and no root `requirements.txt` or `package.json`.
- A new top-level directory is a cross-cutting change (`AGENTS.md` Section 5).
- Directory names are lower-case `kebab-case` (`ai-service`). Python packages and modules are
  `snake_case`.

## 3. `docs/` and `contracts/`

| Path | What it holds |
|---|---|
| `docs/TEAM-SPLIT.md` | ownership, phases, working agreements |
| `docs/DIRECTORY-STRUCTURE.md` | this file |
| `docs/BACKEND-API.md` | Member A |
| `docs/AI-SERVICE.md` | Members B + C |
| `docs/TRANSCRIPTION-SERVICE.md` | Member D |
| `docs/TEACHER-ASSISTED-WORKFLOW.md` | shared |
| `docs/SELF-LEARNING-WORKFLOW.md` | shared |
| `docs/ASR-BENCHMARK.md` | Member D, created with the Phase 1 benchmark (not created yet) |
| `docs/samples/` | invented lectures, one file per lecture, to paste into the studio; `README.md` lists them |
| `docs/RUNNING.md` | running the stack from a fresh clone, with the textbooks and the curriculum load |
| `docs/KNOWN-LIMITS.md` | what does not work yet or works only partly |
| `docs/DEV-CREDENTIALS.md` | the fixed development passwords, the demo school and how to run the backend |
| `docs/DESIGN-SYSTEM.md`, `docs/COMPANION.md` | the web app's design system and the mascot |
| `docs/GLOSSARY.md` | every term used in the docs, in plain words |
| `docs/diagrams/` | the diagrams, as SVG |
| `contracts/{README.md, DECISIONS.md, CHANGELOG.md}` | the conventions, every decision with its reason, and the change log |
| `contracts/openapi/` | backend.yaml, ai-service.yaml, transcription.yaml |
| `contracts/schemas/` | error.json, stage-event.json, generated-content.json, transcript.json, curriculum-context.json |
| `contracts/fixtures/` | ai/, backend/, transcription/, README.md |
| `contracts/retrieval-interface.md` | the Python interface between the agents and retrieval |

- `docs/` is flat. One file per topic. Service docs describe a service; the contract files, not the docs,
  define its API.
- Fixtures are grouped by the service whose API they exercise.

## 4. `backend/` (Member A)

FastAPI, SQLAlchemy 2.1, Alembic, PostgreSQL 16. Laid out like `transcription-service/`: an app factory, one settings
module, one errors module, and one router module per resource. It has its own virtual environment, `backend/.venv`.

| Path | What it holds |
|---|---|
| `backend/Dockerfile` | the image build; runs the migrations, then one uvicorn worker |
| `backend/requirements.txt`, `requirements-dev.txt` | runtime and test dependencies, exact versions |
| `backend/alembic.ini`, `backend/alembic/env.py` | Alembic settings; the environment reads the same database URL as the app |
| `backend/alembic/versions/` | one migration per schema change, never edited after merge |
| `backend/app/main.py` | app factory (`create_app`), database lifetime, router mounting |
| `backend/app/config.py` | the single settings module (database URL, secret key, cookie lifetimes) |
| `backend/app/errors.py` | problem+json, the 400 override for validation errors, handlers |
| `backend/app/db.py` | engine, session factory, the per-request session |
| `backend/app/deps.py` | shared dependencies: CSRF header check, current user, role guards |
| `backend/app/security.py` | password hashing, session tokens and their hashes |
| `backend/app/ids.py` | prefixed opaque id generation (`usr_`, `cls_`, ...) |
| `backend/app/models/` | SQLAlchemy models: `user.py`, `classroom.py`, `content.py`, `quiz.py`, `job.py`, `conversation.py`, `lecture.py`, `session.py` |
| `backend/app/schemas/` | Pydantic request and response models that mirror `backend.yaml` |
| `backend/app/clients/` | httpx clients to other services: `engine.py` (the content engine: studio jobs, revisions of lecture material, lectures) and `ai.py` (the AI service: curriculum, answers, material from a concept) |
| `backend/app/services/` | business logic: `classes.py`, `content.py`, `materials.py` (slide PDFs), `submissions.py` (drafts, send, discard), `quiz.py` (quiz tries), `revisions.py` (the revision job and its thread), `conversations.py` (chats with Mira), `generation.py` (material from a concept), `lectures.py` (lecture owners and processing), `sessions.py` (server-side sign-in sessions), `pagination.py` |
| `backend/app/api/v1/` | one router module per resource: `health`, `auth`, `classes`, `content`, `context`, `conversations`, `curriculum`, `generate`, `jobs`, `lectures`, `quiz`, `teacher` |
| `backend/app/api/v1/__init__.py` | assembles the `/api/v1` router and applies the CSRF check to every route |
| `backend/app/seed.py` | the small development seed the tests use: two demo accounts, one class, three example materials |
| `backend/app/claim_lectures.py` | a one-off command that gives a teacher the lectures uploaded before lectures went through the backend |
| `backend/app/seed_demo.py` | the full development seed: three teachers, six classes, thirty students, example materials in every review state, quiz tries; `--reset` |
| `backend/tests/` | integration tests against a real PostgreSQL in a throwaway database |

Not in the table: a transcription client and an audio storage module. Lectures go through the content engine, which keeps
the audio and talks to the transcription service (P29), so the backend needs neither yet.

Rules:
- Only the backend touches PostgreSQL.
- Routers import `services/` and `schemas/`; `services/` import `models/`; nothing in `services/` imports `api/`.
- One uvicorn worker in the MVP (`contracts/DECISIONS.md` 4.1). Entry point: `app.main:app`.

## 5. `ai-service/` (Members B + C)

| Path | What it holds |
|---|---|
| `ai-service/Dockerfile` | the image build |
| `ai-service/requirements.txt` | runtime dependencies, exact versions |
| `ai-service/app/main.py` | app factory, router mounting, exception handlers |
| `ai-service/app/config.py` | the single settings module |
| `ai-service/app/errors.py` | problem+json and error codes |
| `ai-service/app/generate/` | Member B: /generate/* routers and NDJSON streaming |
| `ai-service/app/generate/routes.py` | one handler per endpoint |
| `ai-service/app/generate/stream.py` | stage events, heartbeat, terminal result or error |
| `ai-service/app/generate/schemas.py` | Pydantic models mirroring ai-service.yaml and generated-content.json |
| `ai-service/app/agents/` | Member B: `answer_agent.py` (Mira's answers), `material_agent.py` (notes, explanation, quiz, slides), `lecture_agent.py` (materials from a lecture), `review.py` (the checker and the retry limit of 5) |
| `ai-service/app/prompts/` | Member B: `answer.py`, `material.py` |
| `ai-service/app/llm/` | Member B: language model client (Gemini today; retry, rate-limit handling, caching) |
| `ai-service/app/retrieval/` | Member C: the only code that talks to Neo4j and ChromaDB |
| `ai-service/app/retrieval/types.py` | Concept, CurriculumContext, ConceptMatch, Passage (from retrieval-interface.md) |
| `ai-service/app/retrieval/interface.py` | the Retriever Protocol |
| `ai-service/app/retrieval/fixture.py` | FixtureRetriever (invented example data, one chapter) |
| `ai-service/app/retrieval/neo4j_chroma.py` | the real retriever |
| `ai-service/app/retrieval/graph.py` | Neo4j queries |
| `ai-service/app/retrieval/vectors.py` | ChromaDB queries and its health check |
| `ai-service/app/retrieval/embedding.py` | the embedding model, on the graphics card |
| `ai-service/app/retrieval/translate.py` | translating Indian-language questions to English for the search |
| `ai-service/app/curriculum/` | Member C: /curriculum/* routers |
| `ai-service/app/curriculum/routes.py` | one handler per `/curriculum/*` endpoint |
| `ai-service/app/curriculum/schemas.py` | Pydantic models for the curriculum responses |
| `ai-service/app/curriculum/sources.py` | the textbook PDF a citation points to |
| `ai-service/tests/{generate/, retrieval/, curriculum/}` and `test_health.py` | mirror app/ |

Rules:
- Agents receive a `Retriever` by constructor injection. Nothing outside `retrieval/` imports `neo4j` or
  `chromadb`.
- `generate/` imports `agents/`, `llm/`, `retrieval.interface` and `retrieval.types` only, never
  `retrieval/neo4j_chroma.py`. The real or fixture retriever is chosen in `main.py`.
- `agents/` and `prompts/` never import `generate/`.
- The service keeps no database and no job table. Entry point: `app.main:app`.
- Open: `main.py`, `config.py`, `errors.py`, `Dockerfile`, `requirements*.txt` have no single owner yet
  (`docs/TEAM-SPLIT.md` Section 11). `CODEOWNERS` lists B and C until the group decides.

## 6. `transcription-service/` (Member D)

| Path | What it holds |
|---|---|
| `transcription-service/Dockerfile` | installs ffmpeg |
| `transcription-service/requirements.txt` | runtime dependencies, exact versions |
| `transcription-service/app/main.py` | app factory, router mounting, exception handlers |
| `transcription-service/app/config.py` | the single settings module |
| `transcription-service/app/errors.py` | problem+json and error codes |
| `transcription-service/app/api/v1/` | health.py, transcribe.py |
| `transcription-service/app/schemas.py` | Pydantic models mirroring transcription.yaml and transcript.json |
| `transcription-service/app/jobs/` | job store (disk or memory only) and runner, one active job per lecture |
| `transcription-service/app/engines/` | one interface, one module per engine |
| `transcription-service/app/engines/base.py` | the engine interface |
| `transcription-service/app/engines/english_whisper.py` | faster-whisper |
| `transcription-service/app/engines/indic_conformer.py` | AI4Bharat IndicConformer, run on the processor in voice-activity chunks |
| `transcription-service/app/engines/hf_whisper.py` | the Hugging Face Whisper checkpoints, with two engines: IndicWhisper and AudioX-South |
| `transcription-service/app/engines/registry.py` | picks an engine from (model, language, optional engine override) |
| `transcription-service/app/diarization/` | pyannote.audio |
| `transcription-service/app/pipeline/` | segments, confidence scoring, quality flag, metadata |
| `transcription-service/benchmarks/` | Phase 1 benchmark scripts. Results go in docs/ASR-BENCHMARK.md |
| `transcription-service/tests/{api/, engines/, pipeline/}` | mirror `app/` |

Rules:
- No database. Audio is read from the shared volume and never deleted here.
- No real classroom audio in the repository. Tests and benchmarks use synthetic or public-dataset
  samples, and benchmark samples stay outside git (`.gitignore` covers `storage/`).
- Entry point: `app.main:app`.

## 6b. `speech-service/` (the group)

| Path | What it holds |
|---|---|
| `speech-service/app/main.py` | the two routes (`/api/v1/speak` and `/api/v1/health`) |
| `speech-service/app/voice.py` | loads the model on the first request and frees it when idle |
| `speech-service/app/text.py` | splitting into sentences, joining the pieces, loudness |
| `speech-service/app/parler.py` | the only file that imports torch |
| `speech-service/app/config.py`, `errors.py` | settings and problem+json |
| `speech-service/tests/` | tests that need neither torch nor the model |
| `speech-service/Dockerfile`, `requirements.txt`, `requirements-dev.txt` | the image and its pinned dependencies |

Its API is not in `contracts/`; only the content engine calls it. See `speech-service/README.md`.

## 7. `frontend/` (Member E)

Next.js 16 with the App Router, React 19 and TypeScript. Styling is plain CSS in `styles/`, not Tailwind: the design is a
hand-built system (tokens, tile colours, raised buttons, motion) that the whole app shares. Node 20.9 or newer.

Files the scaffold generated stay where it put them, with the names it gave them. Everything we add sits beside them,
using Next.js's own "store project files outside of `app`" strategy, so `app/` stays purely for routing.

| Path | What it holds |
|---|---|
| `frontend/{AGENTS.md, CLAUDE.md}` | generated by the scaffold; keep them |
| `frontend/{package.json, tsconfig.json, eslint.config.mjs, next.config.ts}` | scaffold files, edited in place |
| `frontend/Dockerfile` | ours; build arguments `CONTENT_ENGINE_URL` and `BACKEND_URL` |
| `frontend/public/` | static assets |
| `frontend/app/` | ROUTING ONLY: layout, page, error, not-found, route files, `globals.css` |
| `frontend/app/page.tsx` | the landing page |
| `frontend/app/(auth)/{login, register}/` | sign-in and sign-up |
| `frontend/app/(teacher)/{teacher/, studio/, lectures/}` | classes, class detail and its shared chats, review queue and detail, the curriculum; the studio and the lecture library. Teachers only |
| `frontend/app/(student)/student/` | joined classes, class detail, material reader; `learn/` (the curriculum and the student's own material); `ask/` (chats with Mira) |
| `frontend/app/(*)/layout.tsx` | wraps the group in `SessionProvider`; teacher and student groups also add `Gate` |
| `frontend/features/` | one directory per product area; owns its components and hooks |
| `frontend/features/{landing/, studio/, lectures/}` | the landing page (`Hero`, `Story`, `Tiles`, `samples.ts` and `languages.ts` of real engine output, `gsap.ts`); the studio (request form, results, job runner, quiz, slides); the recording library and audio input |
| `frontend/features/{auth/, classes/, review/, materials/}` | session, the sign-in and sign-up page, the page guard; teacher and student class screens; review queue, decision and ask-for-changes; the student reader and the contract-to-reader adapter |
| `frontend/features/studio/SendToReview.tsx` | the studio's "Send to my review queue" button for a signed-in teacher |
| `frontend/features/{curriculum/, chat/, jobs/}` | the curriculum browser and "Make study material"; Mira chats for students and the teacher's read-only class chats; `JobProgress`, which follows a backend job |
| `frontend/components/ui/` | primitives with no product knowledge: `Button`, `Notice`, `Failed`, `Offline`, `EmptyState`, `Loading`, `Markdown` |
| `frontend/components/{brand/, layout/}` | the mark and wordmark, the `Glyph` icon set and the drawn `Art` scenes; `Masthead` |
| `frontend/hooks/` | hooks shared by more than one feature: `useAsync`, `useDocumentTitle`, `useLearningContext` |
| `frontend/lib/api/engine.ts` | hand-written client and types for the content engine (the dev studio) |
| `frontend/lib/api/client.ts` | the one typed client for the backend: `backend`, `call`, `CSRF` |
| `frontend/lib/api/generated/backend.d.ts` | generated from `contracts/openapi/backend.yaml` by `npm run api`; NEVER edited by hand |
| `frontend/lib/{copy.ts, url.ts}` | user-facing wording and error messages; address-bar helpers |
| `frontend/lib/access.mjs` | who may open which address (the rules `proxy.ts` applies); tested in `tests/access.test.mjs` |
| `frontend/lib/api/renew.ts` | on a 401 in a signed-in area, sends the person to sign in and back; used by both clients |
| `frontend/proxy.ts` | the door: before any studio, teacher or student page, and before any request to the content engine, it asks the backend who is signed in and applies `lib/access.mjs` |
| `frontend/styles/` | plain CSS, one file per concern, all built on `tokens.css`; `app/globals.css` imports them |
| `frontend/tests/` | `node --test` |

Rules:
- Do not relocate or rename scaffold files. Add around them. `@/` is the import alias and points at the project root.
- `app/` holds routing files only. Pages compose `features/`; `features/` use `components/`, `hooks/` and `lib/`;
  a feature imports another only to embed one of its pieces in a screen (the review and student screens render the
  studio's `Reader`, a class page shows its `ClassChats`, chats and the curriculum follow jobs with `JobProgress`), to
  use the session from `features/auth`, or for the format names and dates in `features/materials/format.ts`. Code with no
  single owner moves to `components/`, `hooks/` or `lib/`; nothing in `lib/` imports `features/`.
- Backend types come from `lib/api/generated/`. It is committed, because the Docker build context is `frontend/` and
  cannot see `contracts/`. Run `npm run api` after any change to `backend.yaml`.
- Every state-changing backend call passes `params: { header: CSRF }`. The contract makes the header required, so the
  compiler rejects a call that leaves it out.
- The browser calls only `/api/*` on its own address. `next.config.ts` forwards `/api/v1/{auth,users,classes,content,teacher}/*` and
  `/api/v1/jobs/:id/{status,result}` to the backend and everything else under `/api/*` to the content engine, which still
  serves the studio's jobs, lectures and health. Never call ports 8001 or 8002.
- Next.js 16 renamed `middleware.ts` to `proxy.ts`. Do not create `middleware.ts`. `proxy.ts` is the first line of
  defence and `Gate` the second: the studio and everything behind it (`/api/v1/jobs`, `/api/v1/lectures`,
  `/api/v1/health`) is for signed-in teachers only. The content engine has no login of its own, so a new route to it
  must be added to `lib/access.mjs` and the `proxy.ts` matcher, with a test.
- `next build` no longer runs the linter. Run `npm run lint` before every PR.
- If `next build` fails in `/_global-error` with a `useContext` error, `NODE_ENV` is set to `development` in the shell.
- Verify framework behaviour against the docs bundled with the installed `next` package
  (`node_modules/next/dist/docs/`), not from memory of older versions.

## 8. Layering and import rules (all Python services)

Imports point one way: `api` and routes call `services` and the pipeline, which call `models`, `clients`, `storage` and `engines`. `core`, `config` and `errors` are leaves that every layer may use, and they import nothing from the layers above.

- Arrows are the only allowed import direction. `core`, `config` and `errors` are leaves and import
  nothing from the layers above.
- Request/response `schemas` are the public shape and mirror the contract exactly. Database models and
  internal types are separate and never returned directly.
- A change to a schema file that alters the wire format is a contract change, not a refactor.

## 9. `data/` (Member C)

| Path | What it holds |
|---|---|
| `data/graph/schema/` | Neo4j constraints and indexes |
| `data/graph/seeds/` | the hand-written curriculum (`grade6.py` to `grade10.py`) and the graph built from it (`ncert-science.json`) |
| `data/ingestion/` | offline jobs: `build_seed.py` (checks and builds the graph file), `load.py` (PDF text, chunks, embeddings, Neo4j and ChromaDB) |
| `data/eval/` | the retrieval test set and the script that measures it |
| `data/raw/` | the textbook PDFs, one folder per class (`class6-science/chapter-01.pdf` and so on). Not committed (rights unresolved); see `docs/RUNNING.md` |
| `data/processed/` | reserved for derived files. Not committed |

- `raw/` and `processed/` are listed in `.gitignore`. The stores themselves live in Docker volumes and are rebuilt by
  `load.py`.
- Ingestion is offline and separate from the running service. The retriever is read-only.

## 10. Cross-cutting rules

| Rule | Detail |
|------|--------|
| Dockerfile | One per service, in that service's root. Compose builds each from its own directory |
| Dependencies | `requirements.txt` with exact versions, plus `requirements-dev.txt`. Pip is the package manager. Frontend uses `package.json` |
| Entry point | Python services run `app.main:app` |
| Tests | In the service's `tests/`, mirroring `app/`. They may read `contracts/fixtures/` by relative path. Services never read `contracts/` at runtime |
| Test data | Fictional only. No real student, teacher, chat, audio or transcript data (`AGENTS.md` 3.5) |
| Env vars | Defined in `.env.example` and read only through the service's `config.py` |
| Naming | Directories `kebab-case`; Python `snake_case`; React components `PascalCase`; contract fields `snake_case` |
| Generated files | Never edited by hand and marked as generated |
| Empty directories | Not committed. A unit's owner creates a directory when the first file goes in it |

## 11. Changing this structure

- Adding, moving or renaming a directory inside your own unit within these rules: do it, then update
  this file in the same PR.
- Anything else is cross-cutting: a new top-level directory, a directory that another unit reads or
  writes, a change to ownership boundaries, or a rule in Sections 1 or 8. Stop and ask the group
  (`AGENTS.md` Section 5).
