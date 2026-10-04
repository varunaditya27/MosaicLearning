# DIRECTORY STRUCTURE

**Where every file goes. One layout, followed by everyone.**

**Status: draft.** The layout is derived from `docs/TEAM-SPLIT.md` (ownership) and the decisions in
`contracts/DECISIONS.md`. Each owner reviews **their own unit's section** before it is binding. Tool and
library choices that are not decided yet are marked *(owner decides)*. If a rule here is wrong, say so;
do not work around it (see `AGENTS.md`).

---

## 1. Principles

1. **One deployable per top-level directory.** `backend/`, `ai-service/`, `transcription-service/` and
   `frontend/` each build and run on their own, with their own `Dockerfile`, dependency file and tests.
2. **No shared code between services.** There is no common Python package and no cross-service import. The
   only thing services share is `contracts/` (specs, schemas, fixtures), and **no service reads `contracts/`
   at runtime**.
3. **Ownership follows the tree.** Every directory has exactly one owner (`CODEOWNERS`). Where a service
   has two owners, they own disjoint subdirectories.
4. **Thin edges, logic in the middle.** HTTP handlers only validate, call a service function and shape the
   response. Business logic never lives in a route handler.
5. **Dependencies point inward.** Within a service the import direction is fixed (Section 8). Nothing
   imports "up".
6. **Configuration comes from the environment.** One settings module per service reads environment
   variables. Nothing else reads `os.environ`. No secrets or environment-specific values in code.
7. **Tests live next to their unit**, in that unit's `tests/`, and mirror the `app/` layout.

---

## 2. Repository root

```
.
├── AGENTS.md                  rules for people and AI agents (shared)
├── CLAUDE.md                  one line: @AGENTS.md
├── CODEOWNERS                 who owns which path
├── README.md                  project overview and quick start
├── ARCHITECTURE.md            system design and decisions
├── docker-compose.yml         all services; Member A (not created yet)
├── .env.example               every environment variable, no secrets; Member A (not created yet)
├── .gitignore
├── *.png                      existing design diagrams (system, RAG, multi-agent, workflow)
│
├── contracts/                 API contracts. Member A owns; see contracts/README.md
├── docs/                      shared documentation (Section 3)
│
├── backend/                   Member A   Section 4
├── ai-service/                Members B + C   Section 5
├── transcription-service/     Member D   Section 6
├── frontend/                  Member E   Section 7
└── data/                      Member C   Section 9
```

Not committed, created at runtime or locally: `.env`, `storage/` (shared audio volume), `chroma_db/`.
`.gitignore` already blocks them.

Root-level rules:
- **No code at the repository root** and no root `requirements.txt` or `package.json`. The existing
  design diagrams stay at the root until the group decides to move them into `docs/`.
- A new top-level directory is a cross-cutting change (`AGENTS.md` Section 5).
- Directory names are lower-case `kebab-case` (`ai-service`). Python packages and modules are
  `snake_case`.

---

## 3. `docs/` and `contracts/`

```
docs/
├── TEAM-SPLIT.md                    ownership, phases, working agreements
├── DIRECTORY-STRUCTURE.md           this file
├── BACKEND-API.md                   Member A
├── AI-SERVICE.md                    Members B + C
├── TRANSCRIPTION-SERVICE.md         Member D
├── TEACHER-ASSISTED-WORKFLOW.md     shared
├── SELF-LEARNING-WORKFLOW.md        shared
└── ASR-BENCHMARK.md                 Member D, created with the Phase 1 benchmark (not created yet)

contracts/
├── README.md  DECISIONS.md  CHANGELOG.md
├── openapi/       backend.yaml  ai-service.yaml  transcription.yaml
├── schemas/       error.json  stage-event.json  generated-content.json  transcript.json  curriculum-context.json
├── fixtures/      ai/  backend/  transcription/  README.md
└── retrieval-interface.md
```

- `docs/` is flat. One file per topic. Service docs describe a service; the contract files, not the docs,
  define its API.
- Fixtures are grouped by the service whose API they exercise.

---

## 4. `backend/` (Member A)

FastAPI, SQLAlchemy, Alembic.

```
backend/
├── Dockerfile
├── requirements.txt              runtime dependencies, exact versions
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/                 one migration per schema change, never edited after merge
├── app/
│   ├── main.py                   app factory, router mounting, exception handlers (400, problem+json)
│   ├── config.py                 the single settings module
│   ├── api/
│   │   ├── deps.py               shared dependencies (current user, role guards, db session)
│   │   └── v1/                   one router module per resource
│   │       ├── health.py  auth.py  users.py  context.py  classes.py  curriculum.py
│   │       ├── generate.py  jobs.py  content.py  lectures.py  teacher.py  conversations.py
│   │       └── __init__.py       assembles the /api/v1 router
│   ├── core/                     cross-cutting plumbing, no business rules
│   │   ├── security.py           cookies, sessions, CSRF header check
│   │   ├── errors.py             problem+json, error codes, handlers
│   │   ├── idempotency.py        Idempotency-Key handling
│   │   ├── pagination.py         cursor pagination
│   │   └── ids.py                prefixed opaque id generation
│   ├── models/                   SQLAlchemy models, one module per aggregate
│   ├── schemas/                  Pydantic request/response models that mirror backend.yaml exactly
│   ├── services/                 business logic: classes, publishing, reviews, chat visibility, lectures
│   ├── jobs/                     job runner, job state, mapping AI events to Backend SSE events
│   ├── clients/                  httpx clients: ai_service.py, transcription_service.py
│   └── storage/                  shared audio volume: save, delete, path building
└── tests/
    ├── unit/                     pure logic, no network or database
    └── integration/              database and HTTP; AI and Transcription replaced by test doubles
                                  built from contracts/fixtures
```

Rules:
- Only Backend touches PostgreSQL. Only `clients/` calls the AI and Transcription services.
- Routers import `services/` and `schemas/`; `services/` import `models/`, `clients/`, `storage/`; nothing
  in `services/` imports `api/`.
- One uvicorn worker in the MVP (`contracts/DECISIONS.md` 4.1). Entry point: `app.main:app`.

---

## 5. `ai-service/` (Members B + C)

```
ai-service/
├── Dockerfile
├── requirements.txt
├── app/
│   ├── main.py                   app factory, router mounting, exception handlers
│   ├── config.py                 the single settings module
│   ├── errors.py                 problem+json and error codes
│   │
│   ├── generate/        Member B  /generate/* routers, pipeline orchestration, NDJSON streaming
│   │   ├── routes.py             one handler per endpoint
│   │   ├── pipeline.py           Curriculum -> Teaching -> Content -> Review, retry loop (max 5)
│   │   ├── stream.py             stage events, heartbeat, terminal result|error
│   │   └── schemas.py            Pydantic models mirroring ai-service.yaml and generated-content.json
│   ├── agents/          Member B  curriculum_agent.py  teaching_agent.py  content_agent.py  review_agent.py
│   ├── prompts/         Member B  curriculum.py  teaching.py  content.py  review.py
│   ├── llm/             Member B  Groq client wrapper (retry, rate-limit handling, caching)
│   │
│   ├── retrieval/       Member C  the only code that talks to Neo4j and ChromaDB
│   │   ├── types.py              Concept, CurriculumContext, ConceptMatch, Passage (from retrieval-interface.md)
│   │   ├── interface.py          the Retriever Protocol
│   │   ├── fixture.py            FixtureRetriever (invented example data, one chapter)
│   │   ├── neo4j_chroma.py       the real retriever
│   │   ├── graph.py              Neo4j queries
│   │   └── vectors.py            ChromaDB queries and embedding
│   └── curriculum/      Member C  /curriculum/* routers
│       ├── routes.py
│       └── schemas.py
└── tests/
    ├── generate/  agents/  llm/  retrieval/  curriculum/    mirror app/
```

Rules:
- Agents receive a `Retriever` by constructor injection. **Nothing outside `retrieval/` imports `neo4j` or
  `chromadb`.**
- `generate/` imports `agents/`, `llm/`, `retrieval.interface` and `retrieval.types` only, never
  `retrieval/neo4j_chroma.py`. The real or fixture retriever is chosen in `main.py`.
- `agents/` and `prompts/` never import `generate/`.
- The service keeps no database and no job table. Entry point: `app.main:app`.
- **Open:** `main.py`, `config.py`, `errors.py`, `Dockerfile`, `requirements*.txt` have no single owner yet
  (`docs/TEAM-SPLIT.md` Section 10). `CODEOWNERS` lists B and C until the group decides.

---

## 6. `transcription-service/` (Member D)

```
transcription-service/
├── Dockerfile                    installs ffmpeg
├── requirements.txt
├── app/
│   ├── main.py                   app factory, router mounting, exception handlers
│   ├── config.py                 the single settings module
│   ├── errors.py                 problem+json and error codes
│   ├── api/
│   │   └── v1/                   health.py  transcribe.py
│   ├── schemas.py                Pydantic models mirroring transcription.yaml and transcript.json
│   ├── jobs/                     job store (disk or memory only) and runner, one active job per lecture
│   ├── engines/                  one interface, one module per engine
│   │   ├── base.py               the engine interface
│   │   ├── english_whisper.py    faster-whisper
│   │   ├── indic_conformer.py
│   │   ├── indic_whisper.py
│   │   ├── audiox_south.py
│   │   └── registry.py           picks an engine from (model, language, optional engine override)
│   ├── diarization/              pyannote.audio
│   └── pipeline/                 segments, confidence scoring, quality flag, metadata
├── benchmarks/                   Phase 1 benchmark scripts. Results go in docs/ASR-BENCHMARK.md
└── tests/
    └── api/  engines/  pipeline/  mirror app/
```

Rules:
- No database. Audio is read from the shared volume and **never** deleted here.
- **No real classroom audio in the repository.** Tests and benchmarks use synthetic or public-dataset
  samples, and benchmark samples stay outside git (`.gitignore` covers `storage/`).
- Entry point: `app.main:app`.

---

## 7. `frontend/` (Member E)

**Built on the official Next.js 16 scaffold.** Create it with `npx create-next-app@latest frontend` and
accept the recommended defaults (TypeScript, ESLint, Tailwind CSS, App Router, Turbopack, import alias
`@/*`, no `src/` directory). Node 20.9 or newer. Checked against the Next.js docs, version 16.3.8. Record the
exact `next` and `react` versions in `package.json` after scaffolding.

Files the scaffold generates stay **where it puts them, with the names it gives them**. Everything we add
sits beside them, using Next.js's own "store project files outside of `app`" strategy, so `app/` stays
purely for routing.

```
frontend/
├── AGENTS.md  CLAUDE.md          generated by the scaffold; keep them (rules below)
├── package.json  tsconfig.json  eslint.config.mjs  next.config.*  next-env.d.ts   scaffold files
├── .gitignore                    the scaffold's own
├── Dockerfile                    ours
├── public/                       static assets (scaffold)
├── proxy.ts                      only if a request-level proxy is needed (Next 16 name for middleware)
│
├── app/                          ROUTING ONLY: layout, page, loading, error, not-found, route files
│   ├── layout.tsx  page.tsx  globals.css  ...   scaffold files, edited in place
│   ├── (auth)/                   login, register
│   ├── (student)/                context, topics, concepts, chats, my content, my classes
│   └── (teacher)/                lectures, reviews, classes, student chats
│
├── features/                     one directory per product area; owns its components, hooks, state
│   ├── auth/  context/  curriculum/  generation/  conversations/
│   └── lectures/  review/  classes/
├── components/
│   ├── ui/                       design-system primitives, no product knowledge
│   └── shared/                   cross-feature composites
├── lib/
│   ├── api/
│   │   ├── generated/            generated from contracts/openapi/backend.yaml. NEVER edited by hand
│   │   └── client.ts             the one wrapper: base URL, CSRF header, Idempotency-Key, error mapping
│   ├── sse.ts                    EventSource with credentials, snapshot handling
│   └── errors.ts                 maps problem+json `code` to UI behaviour
└── tests/                        ours; the test framework is *(owner decides)*
```

Rules:
- **Do not relocate or rename scaffold files.** Add around them. `@/` is the import alias and points at the
  project root.
- `app/` holds routing files only. Route groups `(auth)`, `(student)`, `(teacher)` organise routes without
  changing URLs. Page-specific helpers may sit in a private `_folder` inside the route segment; anything
  reused goes to `features/`, `components/` or `lib/`.
- Pages in `app/` compose `features/`; `features/` use `components/` and `lib/`; nothing in `lib/` imports
  `features/`.
- **No hand-written API types.** Types come from `lib/api/generated/`. The generator tool is *(owner
  decides)*, and so is whether `generated/` is committed or built.
- The `/api/*` proxy to the Backend is a `rewrites` entry in `next.config.*`. Calls from the browser go only
  to `/api/*` on the same origin, never to ports 8001 or 8002.
- Next.js 16 renamed `middleware.ts` to **`proxy.ts`**. Do not create `middleware.ts`.
- `next build` no longer runs the linter. Run the scaffold's lint script before every PR (`AGENTS.md` 7).
- **Verify framework behaviour against the docs bundled with the installed `next` package**
  (`node_modules/next/dist/docs/`), not from memory of older versions.
- The scaffold's `AGENTS.md` and `CLAUDE.md` give Next.js-specific guidance. Keep them. The repository-root
  `AGENTS.md` wins wherever the two differ; Member E reports any conflict to the group.
- Styling is Tailwind CSS from the scaffold. The component library and package manager are *(owner decides)*;
  commit exactly one lockfile.

---

## 8. Layering and import rules (all Python services)

```
api / routes  ->  services / pipeline  ->  models / clients / storage / engines
     \________________________  core / config / errors  ________________________/
```

- Arrows are the only allowed import direction. `core`, `config` and `errors` are leaves and import
  nothing from the layers above.
- Request/response `schemas` are the **public shape** and mirror the contract exactly. Database models and
  internal types are separate and never returned directly.
- A change to a schema file that alters the wire format is a **contract** change, not a refactor.

---

## 9. `data/` (Member C)

```
data/
├── graph/
│   ├── schema/                   Neo4j constraints and indexes
│   └── seeds/                    curated, reviewable seed data for the graph
├── ingestion/                    offline job: parse, chunk, embed, load into ChromaDB and Neo4j
├── eval/                         retrieval evaluation set and scripts
├── raw/                          source documents. NOT committed (rights unresolved)
└── processed/                    chunks and embeddings. NOT committed
```

- `raw/` and `processed/` are listed in `.gitignore`. **No NCERT text, PDFs or embeddings enter git** until
  the rights question is resolved (`contracts/DECISIONS.md` Section 6).
- Ingestion is offline and separate from the running service. The retriever is read-only.

---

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

- Adding, moving or renaming a directory **inside your own unit** within these rules: do it, then update
  this file in the same PR.
- Anything else is cross-cutting: a new top-level directory, a directory that another unit reads or
  writes, a change to ownership boundaries, or a rule in Sections 1 or 8. Stop and ask the group
  (`AGENTS.md` Section 5).
