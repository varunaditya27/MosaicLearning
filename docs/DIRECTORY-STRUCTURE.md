<div align="center">

# Directory structure

Where every file goes: one layout, followed by everyone. Status: draft.

</div>

The layout is derived from `docs/TEAM-SPLIT.md` (ownership) and the decisions in `contracts/DECISIONS.md`. Each owner reviews their own unit's section before it is binding. Tool and library choices that are not decided yet are marked as owner decides. If a rule here is wrong, say so; do not work around it (see `AGENTS.md`).

Three units are planned and not created yet (`backend/`, `ai-service/` and `transcription-service/`). Two things exist today and sit beside them: `content-engine/`, a standalone service that generates study material and the explainer video, and the web app in `frontend/`. Their layouts are in `content-engine/README.md` and `frontend/README.md`.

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
| `docker-compose.yml` | runs the services; today it holds the content engine and the web app, and Member A extends it |
| `.env.example` | every environment variable, no secrets; Member A (not created yet; the content engine has its own in `content-engine/`) |
| `.gitignore` | files git ignores |
| `LICENSE` | the MIT licence |
| `assets/brand/` | the brand banner, mark and footer |
| `exports/` | videos and PDFs the content engine saves; created at runtime and git-ignored |
| `content-engine/` | the standalone content engine that exists today; see its README |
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
| `docs/glossary.md` | every term used in the docs, in plain words |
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

FastAPI, SQLAlchemy, Alembic.

| Path | What it holds |
|---|---|
| `backend/Dockerfile` | the image build |
| `backend/requirements.txt` | runtime dependencies, exact versions |
| `backend/alembic.ini` | Alembic settings |
| `backend/alembic/env.py` | Alembic environment |
| `backend/alembic/versions/` | one migration per schema change, never edited after merge |
| `backend/app/main.py` | app factory, router mounting, exception handlers (400, problem+json) |
| `backend/app/config.py` | the single settings module |
| `backend/app/api/deps.py` | shared dependencies (current user, role guards, db session) |
| `backend/app/api/v1/` | one router module per resource |
| `backend/app/api/v1/{health.py, auth.py, users.py, context.py, classes.py, curriculum.py}` |  |
| `backend/app/api/v1/{generate.py, jobs.py, content.py, lectures.py, teacher.py, conversations.py}` |  |
| `backend/app/api/v1/__init__.py` | assembles the /api/v1 router |
| `backend/app/core/` | cross-cutting plumbing, no business rules |
| `backend/app/core/security.py` | cookies, sessions, CSRF header check |
| `backend/app/core/errors.py` | problem+json, error codes, handlers |
| `backend/app/core/idempotency.py` | Idempotency-Key handling |
| `backend/app/core/pagination.py` | cursor pagination |
| `backend/app/core/ids.py` | prefixed opaque id generation |
| `backend/app/models/` | SQLAlchemy models, one module per aggregate |
| `backend/app/schemas/` | Pydantic request/response models that mirror backend.yaml exactly |
| `backend/app/services/` | business logic: classes, publishing, reviews, chat visibility, lectures |
| `backend/app/jobs/` | job runner, job state, mapping AI events to Backend SSE events |
| `backend/app/clients/` | httpx clients: ai_service.py, transcription_service.py |
| `backend/app/storage/` | shared audio volume: save, delete, path building |
| `backend/tests/unit/` | pure logic, no network or database |
| `backend/tests/integration/` | database and HTTP; AI and Transcription replaced by test doubles built from contracts/fixtures |

Rules:
- Only Backend touches PostgreSQL. Only `clients/` calls the AI and Transcription services.
- Routers import `services/` and `schemas/`; `services/` import `models/`, `clients/`, `storage/`; nothing
  in `services/` imports `api/`.
- One uvicorn worker in the MVP (`contracts/DECISIONS.md` 4.1). Entry point: `app.main:app`.

## 5. `ai-service/` (Members B + C)

| Path | What it holds |
|---|---|
| `ai-service/Dockerfile` | the image build |
| `ai-service/requirements.txt` | runtime dependencies, exact versions |
| `ai-service/app/main.py` | app factory, router mounting, exception handlers |
| `ai-service/app/config.py` | the single settings module |
| `ai-service/app/errors.py` | problem+json and error codes |
| `ai-service/app/generate/` | Member B: /generate/* routers, pipeline orchestration, NDJSON streaming |
| `ai-service/app/generate/routes.py` | one handler per endpoint |
| `ai-service/app/generate/pipeline.py` | Curriculum, Teaching, Content, then Review, retry loop (max 5) |
| `ai-service/app/generate/stream.py` | stage events, heartbeat, terminal result|error |
| `ai-service/app/generate/schemas.py` | Pydantic models mirroring ai-service.yaml and generated-content.json |
| `ai-service/app/agents/` | Member B: curriculum_agent.py, teaching_agent.py, content_agent.py, review_agent.py |
| `ai-service/app/prompts/` | Member B: curriculum.py, teaching.py, content.py, review.py |
| `ai-service/app/llm/` | Member B: language model client (Gemini today; retry, rate-limit handling, caching) |
| `ai-service/app/retrieval/` | Member C: the only code that talks to Neo4j and ChromaDB |
| `ai-service/app/retrieval/types.py` | Concept, CurriculumContext, ConceptMatch, Passage (from retrieval-interface.md) |
| `ai-service/app/retrieval/interface.py` | the Retriever Protocol |
| `ai-service/app/retrieval/fixture.py` | FixtureRetriever (invented example data, one chapter) |
| `ai-service/app/retrieval/neo4j_chroma.py` | the real retriever |
| `ai-service/app/retrieval/graph.py` | Neo4j queries |
| `ai-service/app/retrieval/vectors.py` | ChromaDB queries and embedding |
| `ai-service/app/curriculum/` | Member C: /curriculum/* routers |
| `ai-service/app/curriculum/routes.py` |  |
| `ai-service/app/curriculum/schemas.py` |  |
| `ai-service/tests/{generate/, agents/, llm/, retrieval/, curriculum/}` | mirror app/ |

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
| `transcription-service/app/engines/indic_conformer.py` |  |
| `transcription-service/app/engines/indic_whisper.py` |  |
| `transcription-service/app/engines/audiox_south.py` |  |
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

## 7. `frontend/` (Member E)

Built on the official Next.js 16 scaffold. Create it with `npx create-next-app@latest frontend` and
accept the recommended defaults (TypeScript, ESLint, Tailwind CSS, App Router, Turbopack, import alias
`@/*`, no `src/` directory). Node 20.9 or newer. Checked against the Next.js docs, version 16.3.8. Record the
exact `next` and `react` versions in `package.json` after scaffolding.

Files the scaffold generates stay where it puts them, with the names it gives them. Everything we add
sits beside them, using Next.js's own "store project files outside of `app`" strategy, so `app/` stays
purely for routing.

| Path | What it holds |
|---|---|
| `frontend/{AGENTS.md, CLAUDE.md}` | generated by the scaffold; keep them (rules below) |
| `frontend/{package.json, tsconfig.json, eslint.config.mjs, next.config.*, next-env.d.ts}` | scaffold files |
| `frontend/.gitignore` | the scaffold's own |
| `frontend/Dockerfile` | ours |
| `frontend/public/` | static assets (scaffold) |
| `frontend/proxy.ts` | only if a request-level proxy is needed (Next 16 name for middleware) |
| `frontend/app/` | ROUTING ONLY: layout, page, loading, error, not-found, route files |
| `frontend/app/{layout.tsx, page.tsx, globals.css, ...}` | scaffold files, edited in place |
| `frontend/app/(auth)/` | login, register |
| `frontend/app/(student)/` | context, topics, concepts, chats, my content, my classes |
| `frontend/app/(teacher)/` | lectures, reviews, classes, student chats |
| `frontend/features/` | one directory per product area; owns its components, hooks, state |
| `frontend/features/{auth/, context/, curriculum/, generation/, conversations/}` |  |
| `frontend/features/{lectures/, review/, classes/}` |  |
| `frontend/components/ui/` | design-system primitives, no product knowledge |
| `frontend/components/shared/` | cross-feature composites |
| `frontend/lib/api/generated/` | generated from contracts/openapi/backend.yaml. NEVER edited by hand |
| `frontend/lib/api/client.ts` | the one wrapper: base URL, CSRF header, Idempotency-Key, error mapping |
| `frontend/lib/sse.ts` | EventSource with credentials, snapshot handling |
| `frontend/lib/errors.ts` | maps problem+json `code` to UI behaviour |
| `frontend/tests/` | ours; the test framework is *(owner decides)* |

Rules:
- Do not relocate or rename scaffold files. Add around them. `@/` is the import alias and points at the
  project root.
- `app/` holds routing files only. Route groups `(auth)`, `(student)`, `(teacher)` organise routes without
  changing URLs. Page-specific helpers may sit in a private `_folder` inside the route segment; anything
  reused goes to `features/`, `components/` or `lib/`.
- Pages in `app/` compose `features/`; `features/` use `components/` and `lib/`; nothing in `lib/` imports
  `features/`.
- No hand-written API types. Types come from `lib/api/generated/`. The generator tool is *(owner
  decides)*, and so is whether `generated/` is committed or built.
- The `/api/*` proxy to the Backend is a `rewrites` entry in `next.config.*`. Calls from the browser go only
  to `/api/*` on the same origin, never to ports 8001 or 8002.
- Next.js 16 renamed `middleware.ts` to `proxy.ts`. Do not create `middleware.ts`.
- `next build` no longer runs the linter. Run the scaffold's lint script before every PR (`AGENTS.md` 7).
- Verify framework behaviour against the docs bundled with the installed `next` package
  (`node_modules/next/dist/docs/`), not from memory of older versions.
- The scaffold's `AGENTS.md` and `CLAUDE.md` give Next.js-specific guidance. Keep them. The repository-root
  `AGENTS.md` wins wherever the two differ; Member E reports any conflict to the group.
- Styling is Tailwind CSS from the scaffold. The component library and package manager are *(owner decides)*;
  commit exactly one lockfile.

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
| `data/graph/seeds/` | curated, reviewable seed data for the graph |
| `data/ingestion/` | offline job: parse, chunk, embed, load into ChromaDB and Neo4j |
| `data/eval/` | retrieval evaluation set and scripts |
| `data/raw/` | source documents. NOT committed (rights unresolved) |
| `data/processed/` | chunks and embeddings. NOT committed |

- `raw/` and `processed/` are listed in `.gitignore`. No NCERT text, PDFs or embeddings enter git until
  the rights question is resolved (`contracts/DECISIONS.md` Section 6).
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
