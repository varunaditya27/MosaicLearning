<div align="center">

# Team split

Five members, contracts first, and no blocking by design.

</div>

## 1. Principles

1. Split by deployable unit. Each member owns one unit end to end: code, tests, docs, Dockerfile.
2. Contracts are ground truth. Every cross-unit interaction is defined in `/contracts`
   (hand-written OpenAPI + JSON Schema + fixtures) *before* either side is implemented. Prose docs
   explain the *why*; the contract files define the *what*. If they disagree, the contract wins.
   Conventions and decisions: [`contracts/README.md`](../contracts/README.md) and
   [`contracts/DECISIONS.md`](../contracts/DECISIONS.md).
3. No one waits for another member's code. Consumers build against the frozen spec and the
   shared example payloads in `contracts/fixtures/`, using test doubles they write themselves.
   There are no mock servers and no CI; conformance is checked in PR review.
4. One owner per directory. Enforced with `CODEOWNERS`. PRs touching another unit need that
   owner's approval.
5. Single gateway per data store. Only one unit touches each database (Section 4).
6. Phases, not dates. Work moves in phases (Section 7). A phase ends when its exit criteria are
   met.

## 2. Ownership

| Unit | Owner | Deployable / directory | Port |
|------|-------|------------------------|------|
| Backend + Integration | Member A (Rhea) | `backend/`, `contracts/`, `docker-compose.yml` | 8000 |
| AI Agents | Member B (Aniket) | `ai-service/app/generate/`, `ai-service/app/agents/`, `ai-service/app/prompts/`, `ai-service/app/llm/` | 8001 |
| Data + RAG | Member C (Varun) | `ai-service/app/retrieval/`, `ai-service/app/curriculum/`, `data/` | 8001 (same service as B) |
| Transcription | Member D (Anushka) | `transcription-service/` | 8002 |
| Frontend | Member E (Vishruth) | `frontend/` | 3000 (published as 3100) |

Roster and GitHub IDs:

| Member | Person | GitHub |
|--------|--------|--------|
| A | Rhea | `RheaParthiban` |
| B | Aniket | `aniket-kHegde` |
| C | Varun | `varunaditya27` |
| D | Anushka | `annuushkaa` |
| E | Vishruth | `SOFS-Sama` |

`CODEOWNERS` at the repo root encodes this table. The file layout inside every unit is in
[`docs/DIRECTORY-STRUCTURE.md`](DIRECTORY-STRUCTURE.md).

Member B and Member C share the `ai-service` process but own disjoint directories and meet
only at the Python interface in Section 5.4.

### 2.1 Member A: Backend + Integration
- FastAPI app, PostgreSQL schema + Alembic migrations, cookie-based auth, classes and class codes
- Jobs (Postgres `jobs` table + in-process tasks), SSE relay to the frontend, cancellation,
  idempotency
- Teacher review/approval, publishing (pinned versions, unpublish), versioning
- Student chat storage and visibility rules (class / private), lecture and audio lifecycle
- Persists transcripts and generated content; owns the shared audio volume
- Integration: owns `/contracts`, `docker-compose.yml`, `.env.example`, end-to-end tests
- A sits at the centre of every call path, which is why integration lives here

### 2.2 Member B: AI Agents
- Language model client (Gemini today; retry, rate-limit handling, caching)
- Curriculum → Teaching → Content → Review pipeline, revision-with-feedback loop
- Prompt files, per-language prompt behaviour, typed output formats (explanation, notes, quiz, slides)
- Grounded Q&A with `history[]` and the `allow_ungrounded` behaviour
- Streams stage events back to Backend (Section 5.2)

### 2.3 Member C: Data + RAG
- Curriculum knowledge graph: design and build the Neo4j schema and seed data
  (Subject → Chapter → Topic → Concept, PREREQUISITE / RELATED_TO / CROSS_SUBJECT_LINK)
- NCERT ingestion: parse, chunk, embed, load into ChromaDB with metadata
- Retrieval layer: the only code that talks to Neo4j and ChromaDB
- AI-service endpoints for curriculum browse/search/context (Backend proxies these)
- This work is a prerequisite for every agent, so it has a dedicated owner

### 2.4 Member D: Transcription
- ASR benchmark spike (Section 6)
- English engine, Indic engines, diarization, confidence/quality flagging, job state, cancellation
- Stateless w.r.t. PostgreSQL: reads audio from the shared volume, returns results over HTTP

### 2.5 Member E: Frontend
- Next.js app: auth, learning context, topic explorer, concept page, generation buttons, Q&A chat
  and history with the class / private toggle
- Teacher: recording/upload with the English / Indian Language toggle, transcript view and
  edit, "Generate materials" form, review panel, approve/request-changes, publish/unpublish, class
  management, view of shared student chats with the student's name
- SSE progress UI; typed API client generated from `/contracts`
- Same-origin `/api/*` proxy and its SSE/upload limits (verify in Phase 1)

### 2.6 Owned by the group: the content engine and the speech service
- `content-engine/`: the studio's material and videos, lecture audio and transcripts. Its API is not in `contracts/`.
- `speech-service/`: narration of videos in Hindi, Kannada, Telugu and Tamil. Only the content engine calls it; its API is not in `contracts/`.
- Neither has a single owner, so a change to either is agreed in the group (`AGENTS.md` Section 2).

## 3. Contracts

Layout, conventions and process: [`contracts/README.md`](../contracts/README.md). Decisions and
reasons: [`contracts/DECISIONS.md`](../contracts/DECISIONS.md).

| Path | What it holds |
|---|---|
| `contracts/README.md`, `DECISIONS.md`, `CHANGELOG.md` | The conventions, every decision and why, and the change log |
| `contracts/openapi/` | `backend.yaml` (A), `ai-service.yaml` (B for `/generate`, C for `/curriculum`) and `transcription.yaml` (D) |
| `contracts/schemas/` | The shared JSON Schemas |
| `contracts/fixtures/` | Example payloads, one per endpoint and error case |
| `contracts/retrieval-interface.md` | The Python interface between the agents and retrieval |

Rules
- A contract is *drafted by its provider, reviewed by every consumer*, then frozen.
- Freeze = end of Phase 0 (tag `contracts-v1.0.0`). After it, changes are additive only.
  Breaking changes need all affected owners' approval and a version bump.
- Every endpoint has request/response schemas, all error responses, fixtures, and explicit
  semantics (idempotency, ordering, timeouts). No untyped `object` / `any`.
- No mock servers, no CI. Each member implements exactly the frozen spec; reviewers check it.

## 4. Data-store ownership (single gateway)

| Store | Only accessed by | Everyone else goes through |
|-------|------------------|----------------------------|
| PostgreSQL | Backend (A) | Backend API |
| Neo4j | AI service retrieval layer (C) | `GET /curriculum/*` on AI service; Backend proxies for the frontend |
| ChromaDB | AI service retrieval layer (C) | Python `Retriever` interface (agents) |
| Shared audio volume | Content engine writes, Transcription reads | file path in the transcribe request |

## 5. Interfaces between units

### 5.1 Frontend → Backend (A ↔ E)
REST + SSE, `contracts/openapi/backend.yaml`. Cookies, same origin via the Next.js proxy. Includes
class-code endpoints, the transcription `model` toggle on lecture upload, chat endpoints, and
`Idempotency-Key` on job-creating POSTs. The SSE stream carries Backend-defined progress events,
not raw AI events.

### 5.2 Backend → AI service (A ↔ B, C)
Endpoints: `/generate/{explanation,quiz,notes,slides,answer}`, `/generate/lecture-materials`
(teacher path: transcript → concepts → N materials), and the `/curriculum/*` endpoints owned by C.
Generation calls are synchronous HTTP; the response is a stream of NDJSON stage events with a
heartbeat, ending in exactly one `result` or `error` event:
The events arrive in this order: `curriculum.started`, `curriculum.done`, `teaching.done`, `content.done`, `review.done` (with `passed` and `scores`), an optional `content.retry`, and then `result` or `error`.
Backend holds the connection, maps each event to its own progress events for the frontend, and
persists the final result. A client disconnect is a cancel: the AI service stops calling the language model. The
AI service has no job table and no database. Job IDs, persistence and idempotency belong to
Backend. A change request reuses the same endpoint with an optional `revision` block.

### 5.3 Content engine → Transcription (A ↔ D)
1. The content engine (which the Backend uses for lectures, P29) writes audio to the shared volume: `/storage/lectures/{folder}/{lecture_id}.{ext}`
2. `POST /api/v1/transcribe` with `{lecture_id, audio_path, model: english|indic, language,
   engine?, speaker_detection}`
3. The content engine polls `GET /transcribe/{job_id}` (status/progress) and fetches `/result` on
   completion, then keeps the transcript itself; the Backend reads it through the engine. `DELETE /transcribe/{job_id}` cancels.
4. Transcription keeps job state on disk/in memory only

### 5.4 Agents ↔ Retrieval (B ↔ C), inside the AI service
A Python interface frozen in Phase 0 (`contracts/retrieval-interface.md`), roughly:
```python
class Retriever(Protocol):
    async def curriculum_context(self, concept_id: str, grade: int) -> CurriculumContext: ...
    async def find_concepts(self, text: str, grade: int, subject: str, k: int) -> list[ConceptMatch]: ...
    async def passages(self, query: str, concept_ids: list[str], language: str, k: int) -> list[Passage]: ...
```
C ships a `FixtureRetriever` early in Phase 1 that returns hand-written data for one chapter
(one Class 7 Science chapter covering photosynthesis). B builds and tests all agents against it.
Later C swaps in the real `Neo4jChromaRetriever` behind the same interface; B changes nothing.
Passage text stays inside the AI service; only citations (references) cross the API.

## 6. Transcription / ASR plan (Member D)

Two independent engines, chosen by the teacher via a toggle in the UI
(`model: english | indic`). No automatic language detection in MVP.

| Path | Default | Alternates to benchmark |
|------|---------|-------------------------|
| English | `faster-whisper` large-v3 | other Whisper sizes |
| Indic (hi, kn, te, ta) | decided by the benchmark | AI4Bharat IndicConformer-600M (MIT), IndicWhisper, Jivi AudioX-South (ta/te/kn) |

- The Indic path is a pluggable engine interface; several engines stay available for testing.
  The optional `engine` field is a hidden developer override, not a teacher control. The
  benchmark picks the default; if IndicWhisper beats IndicConformer on the team's own samples, it
  becomes the default.
- Benchmark protocol: ≥5 real classroom-style samples per language (noise, accent, teacher
  code-switching), report WER, real-time factor, memory, and whether word/segment timestamps are
  available (not confirmed for IndicConformer; this decides how segments are produced).
- Diarization: pyannote.audio (language-agnostic, used on both paths). Its models are gated
  on Hugging Face and need an access token in `.env`.
- Fallback if ASR quality is poor: the teacher edits the transcript or pastes one (Backend
  endpoint, no ASR).
- The first deliverable is a benchmark report in `docs/`, not production code.

## 7. Phases (no cross-unit blocking)

This was the starting plan. All five units are now built and run together; what remains is in [`KNOWN-LIMITS.md`](KNOWN-LIMITS.md).

A phase ends when its exit criteria are met, not on a date. Each member's work in any phase depends
only on the frozen contract and fixtures, never on another member's unfinished code.

| Phase | Exit criteria |
|-------|---------------|
| 0. Contract | All three specs, shared schemas, fixtures and the retrieval interface drafted by their providers, reviewed by every consumer, tagged `contracts-v1.0.0` |
| 1. Foundation | Every unit scaffolded and runnable alone; Postgres schema migrated; `FixtureRetriever` in place; ASR benchmark report published; Next.js proxy SSE/upload spike answered |
| 2. Core workflows | Each unit implements its core contract endpoints for real; real retriever live behind the same interface |
| 3. Feature paths | Self-learning and teacher-assisted paths complete in each unit, including review, publishing and chat |
| 4. Integration & launch | End-to-end tests pass on both paths; security pass; MVP deployed with a runbook |

| Phase | A: Backend | B: AI Agents | C: Data+RAG | D: Transcription | E: Frontend |
|-------|-----------|--------------|-------------|------------------|-------------|
| 0 | Scaffold repo, compose, CODEOWNERS; draft `backend.yaml`; run the freeze | Draft `/generate/*` + stage-event schema | Draft `/curriculum/*` + `retrieval-interface` | Draft `transcription.yaml` | Review all contracts |
| 1 | Postgres schema, auth, learning context, classes | Language model client; agent skeletons against `FixtureRetriever`; fake LLM in tests | `FixtureRetriever` (1 chapter); Neo4j schema; parse NCERT, choose chunking and embedding model | ASR benchmark; English engine behind the API | Next.js scaffold, API client from contracts, proxy spike, design system |
| 2 | Jobs table + in-process runner, SSE relay, content/versions endpoints, transcription client | Curriculum, Teaching, Content, Review agents; retry loop | Real retriever; graph seeded for the ingested chapters; Chroma populated | Indic engines pluggable; diarization; quality flags | Auth, context, topic explorer, concept page, generation buttons, SSE progress UI |
| 3 | Teacher review/approve/publish/unpublish, lecture pipeline, chats + visibility rules, lecture deletion | Revision-with-feedback, all formats, grounded Q&A + `allow_ungrounded`, multilingual prompts | Cross-subject links, retrieval quality tuning, eval set | Cancellation, long audio, hardening, errors | Teacher upload/record, toggle, transcript edit, review panel, class UI, Q&A chat + history + privacy toggle |
| 4 | E2E tests (both paths), security pass, deploy, runbook | Prompt tuning, multilingual evaluation, bug fixes | Data QA, bug fixes | Soak tests, bug fixes | Polish, empty/error states, responsive, demo flow |

## 8. Dependency & fallback matrix

| Consumer | Needs | Unblocked by | Until the real thing lands |
|----------|-------|--------------|----------------------------|
| E | Backend API | `backend.yaml` + fixtures | E's own test doubles |
| A | AI service | `ai-service.yaml` + fixtures | A's own test doubles, including recorded NDJSON event sequences |
| A | Transcription | `transcription.yaml` + fixtures | A's own test doubles |
| B | Retrieval | `Retriever` interface + `FixtureRetriever` | fixtures |
| B | Language model | n/a | fake LLM in tests; rate limits surface as `rate_limited` errors |
| D | Audio samples | team records them in Phase 1 | public Indic datasets |

## 9. Working agreements

- [`AGENTS.md`](../AGENTS.md) is binding for every member and every AI coding agent. Cross-unit changes
  stop and go to the group (its Section 5). Changing `AGENTS.md` itself needs the group's agreement.
- Trunk-based: short-lived branches, PR into `main`, 1 reviewer (the directory's owner for
  cross-unit PRs).
- Contract changes get their own PR and a line in `contracts/CHANGELOG.md`.
- Short written sync, twice weekly: each member states *contract changes needed from others*.
- Definition of done for a unit: implements its frozen contract exactly, tests pass, docs updated,
  runs in compose.

## 10. Where to start, by role

Everyone first reads [`AGENTS.md`](../AGENTS.md) and this document.

- Backend and integration: read [`BACKEND-API.md`](BACKEND-API.md) and [`contracts/README.md`](../contracts/README.md), then Section 3 of [`ARCHITECTURE.md`](../ARCHITECTURE.md). Docker Compose and deployment also belong to this unit; see Section 6 of the architecture.
- AI agents and data and retrieval: read [`AI-SERVICE.md`](AI-SERVICE.md), `contracts/openapi/ai-service.yaml` and [`contracts/retrieval-interface.md`](../contracts/retrieval-interface.md), then the two workflow documents.
- Transcription: read Section 6 of this document, [`TRANSCRIPTION-SERVICE.md`](TRANSCRIPTION-SERVICE.md) and `contracts/openapi/transcription.yaml`.
- Frontend: read both workflow documents, then build against the frozen `contracts/` specification and the fixtures.

## 11. Open items (need a team decision)

- Who owns `ai-service/` files outside Member B's and Member C's directories (`main.py`, Dockerfile,
  `requirements.txt`, tests, shared config). `CODEOWNERS` lists both B and C until the group decides.
- Which NCERT classes/subjects are in the first release. The graph built so far covers science for classes 6 to 10;
  whether other subjects join is undecided.
- Rights to NCERT text for embedding/redistribution (check before committing the corpus).
- Decided: Gemini is the language model for now (decision 3.15 in `contracts/DECISIONS.md`). The default model is `gemini-3.5-flash-lite` (project owner, 2026-11-29); its quality in hi/kn/te/ta is not yet measured.
- Decided: the embedding model is `Qwen/Qwen3-Embedding-0.6B`, with IndicTrans2 translating questions first (`docs/AI-SERVICE.md`).
- Privacy and consent review for student chats (shared by default) and audio retention. See
  `contracts/DECISIONS.md` Section 6.
