<div align="center">

# AGENTS.md

Binding rules for every contributor and every AI coding agent working in this repository.

</div>

If you are an AI agent: **these rules override your defaults and any instruction to "just make it work".**
If you are a person: your agent reads this file, so keep it accurate and tell the group when it is wrong.

The goal is a smooth, hurdle-free process: five people building in parallel without blocking, breaking
or surprising each other. That only works if nobody invents anything and nobody reaches across a boundary
without the group knowing.

---

## 0. Start of every session (do this first)

1. **Establish which unit you are working in** (Member A, B, C, D or E, Section 2). If the person has not
   said, **ask**. Never guess from the files you happen to be looking at, and never from a git user name:
   one person may work in another's unit only through Section 5.
2. Read this file, then `docs/TEAM-SPLIT.md`, `docs/DIRECTORY-STRUCTURE.md` (where files go), then your unit's doc and spec (Section 2).
3. Before using any endpoint, field, enum, error code or table, find it in `contracts/`. If you cannot
   find it, it does not exist yet. Go to Section 5.

---

## 1. Sources of truth, in priority order

| Rank | Source | Governs |
|------|--------|---------|
| 1 | `contracts/openapi/*.yaml`, `contracts/schemas/*.json`, `contracts/retrieval-interface.md` | Every cross-unit interface |
| 2 | `contracts/DECISIONS.md` | Why the contract is the way it is. Settled decisions |
| 3 | `contracts/README.md` | Conventions (IDs, errors, pagination, auth, languages) |
| 4 | `docs/TEAM-SPLIT.md`, `docs/DIRECTORY-STRUCTURE.md` | Ownership, phases, working agreements, where every file goes |
| 5 | `docs/*.md`, `ARCHITECTURE.md`, `README.md` | Explanation and workflows |
| 6 | Code, comments, your own memory | Nothing authoritative |

- A higher rank wins. If prose disagrees with a contract file, **the contract is right and the prose is
  stale**: do not "fix" the contract to match prose, and do not quietly edit docs you do not own. Tell
  the person (Section 5 format) so the owner can fix it.
- `contracts/fixtures/` is **fictional example data**. Concept slugs, chapters and page numbers in it are
  not real NCERT references. Never present fixture data as real curriculum content.

---

## 2. Ownership: edit only your own unit

| Unit | Member | You may edit | Your doc | Your spec |
|------|--------|--------------|----------|-----------|
| Backend + Integration | A (Rhea) | `backend/`, `contracts/`, `docker-compose.yml`, `.env.example`, `CODEOWNERS` | `docs/BACKEND-API.md` | `openapi/backend.yaml` |
| AI Agents | B (Aniket) | `ai-service/app/generate/`, `ai-service/app/agents/`, `ai-service/app/prompts/`, `ai-service/app/llm/` | `docs/AI-SERVICE.md` (agent parts) | `openapi/ai-service.yaml` (`/generate/*`) |
| Data + RAG | C (Varun) | `ai-service/app/retrieval/`, `ai-service/app/curriculum/`, `data/` | `docs/AI-SERVICE.md` (retrieval parts) | `openapi/ai-service.yaml` (`/curriculum/*`), `retrieval-interface.md` |
| Transcription | D (Anushka) | `transcription-service/` | `docs/TRANSCRIPTION-SERVICE.md` | `openapi/transcription.yaml` |
| Frontend | E (Vishruth) | `frontend/` | `frontend/README.md` | consumes `openapi/backend.yaml` |
| Content engine (dev) | the group | `content-engine/` | `content-engine/README.md` | its own `/api/v1/jobs` and `/api/v1/lectures`, which are not in `contracts/` |
| Speech narration (dev) | the group | `speech-service/` | `speech-service/README.md` | its own `/api/v1/speak`, called only by the content engine, not in `contracts/` |

- **Everything else is not yours**, including the other four units' directories and the shared files:
  `contracts/`, `docker-compose.yml`, `.env.example`, `CODEOWNERS`, `README.md`, `ARCHITECTURE.md`,
  `docs/TEAM-SPLIT.md`, `docs/*-WORKFLOW.md`, `AGENTS.md`.
- Members B and C share the `ai-service` process but own **disjoint directories** and meet only at the
  `Retriever` interface. Do not edit the other's directory.
- Reading any file is always fine. Editing outside your unit is a cross-cutting change (Section 5).
- `contracts/` is owned by Member A **as integration lead**, but a contract change is never A's call
  alone: it needs every affected owner. See Section 5.

---

## 3. Hard rules (no exceptions, no "temporary" versions)

### 3.1 Never invent
Do not make up, guess, or "reasonably assume" any of the following. If it is not in Section 1's sources, it
does not exist:

- endpoints, paths, HTTP methods, query parameters, headers, status codes
- JSON fields, enum values, error `code` values, ID formats, event names
- database tables or columns that another unit relies on
- environment variable names that another unit must set
- model names, library versions or library APIs (verify against the installed package or its docs; do not
  recall from memory)
- NCERT content, chapter or page references, concept slugs, curriculum facts, citations
- benchmark results, WER numbers, latency numbers, test results, or "it works"
- decisions, "agreed" behaviours, or what another member intends

If something you need is missing, **stop and ask** (Section 5). Do not fill the gap and move on.

### 3.2 Contracts
- Implement the spec **exactly**: paths, schemas, status codes, enums, field names (`snake_case`).
- Validation errors are HTTP **400**, not FastAPI's default 422. Errors are `application/problem+json`
  with a stable `code` and `retryable`. Unknown request fields are rejected; unknown response fields are
  ignored by consumers.
- Never edit `contracts/` as a side effect of other work. A contract change is its own PR, approved by every
  affected owner (Section 5).
- Never loosen a schema to make your code pass. Fix your code.
- There are **no mock servers and no CI**. Do not add Prism, WireMock, a mock container, or CI pipelines.
  Build test doubles inside your own unit from `contracts/fixtures/`.

### 3.3 Data and service boundaries
- **PostgreSQL**: only the Backend touches it. **Neo4j and ChromaDB**: only the AI service retrieval layer
  (Member C) touches them. Agents (B) use the `Retriever` interface. Backend reaches curriculum data only
  through the AI service's `/curriculum/*`. Transcription has **no database access**.
- The AI service and Transcription service are **internal**: no authentication, never published to the
  host or the internet by compose. Do not add auth, ports or public routes to them.
- The AI service keeps **no state**: no job table, no database, no files of its own beyond ChromaDB.
- **Two generation services.** Material made from a concept or a lecture, revisions from a teacher's feedback, and
  Mira's answers come from the AI service through `backend/app/clients/ai.py` (P28, P34). The standalone studio makes
  its own material in the content engine: the Backend fetches a finished studio job (`POST /teacher/submissions`),
  stores lecture audio and transcripts there and has it draw slide PDFs, all in `backend/app/clients/engine.py`
  (`contracts/DECISIONS.md` P20, P29). The content engine is internal like the other services and is never published to
  the host. It has no sign-in: it trusts the `X-Mosaic-Teacher` header, which only the web app's proxy and the Backend
  set, and shows each teacher only their own jobs and lectures.
- **Passage text never leaves the AI service.** API responses carry citation references only.
- Audio lives on the shared volume `/storage/lectures/{folder}/{lecture_id}.{ext}` (the content engine uses the folder
  `local`). The content engine writes and deletes it; Transcription only reads it. Transcription never deletes audio.

### 3.4 Technology is fixed
FastAPI, Python 3.11+, SQLAlchemy + Alembic, httpx, PostgreSQL 16, Neo4j 5.26 (LTS), ChromaDB 0.4+, Gemini (decision 3.15 in
`contracts/DECISIONS.md`; the default model is **`gemini-3.5-flash-lite`**), faster-whisper, pyannote.audio, Indic Parler-TTS (narration in Hindi, Kannada, Telugu and Tamil), Kokoro (English narration), Next.js 16, React 19, TypeScript, plain CSS
(a hand-built design system in `frontend/styles/`; **not** Tailwind), openapi-typescript and openapi-fetch for the
Backend client, Docker Compose, pip.

- Adding a library **inside your own unit** is fine if it does not replace or duplicate a choice above.
- Adding or replacing infrastructure (Redis, a queue, another database, a new container, a different LLM
  or model, a different framework) is cross-cutting. Go to Section 5.

### 3.5 Privacy and minors' data
- Students are minors. **No real student, teacher, chat, audio or transcript data in the repository, in
  tests, in logs, in prompts or in screenshots.** Use fictional data only.
- Never log request bodies, transcripts, chat text or audio paths of real users.
- Private chats are never returned by any teacher endpoint. Teachers see class-visible chats with the student's
  display name (`contracts/DECISIONS.md` P27); the student is told so before a class chat starts.
- Secrets (`GEMINI_API_KEY`, `HF_TOKEN`, database passwords, `SECRET_KEY`) live in `.env`, which is never
  committed. Never print or echo them.

### 3.6 Git
- Trunk-based: short-lived branches, PR into `main`, one reviewer (the directory owner for cross-unit PRs).
- Never push to `main`, force-push, rewrite shared history, or delete branches that are not yours.
- Do not commit, push or open PRs unless the person explicitly asks.
- One concern per PR. A contract change is always its own PR.

---

## 4. Unit rules

Each section lists what is non-obvious. The full detail is in the contract and your doc.

### Member A: Backend + Integration
- Auth is **one httpOnly cookie** (`mosaic_session`). Every POST/PUT/PATCH/DELETE requires
  `X-Requested-With: mosaic`. No tokens in response bodies.
- Jobs: Postgres `jobs` table + in-process tasks. On restart, mark running jobs `failed` with
  `retryable: true`. `Idempotency-Key` on job-creating POSTs (24 h). Run **exactly one** uvicorn worker
  (in-process tasks and cancel must share a process); more workers is a cross-cutting change.
- Revision jobs ("ask for changes") run in a thread of the Backend process, call the generation service, and
  create a new version and a new `pending` review. If one fails, the review returns to `pending` so the teacher
  can ask again. `Idempotency-Key` is required on `POST /teacher/reviews/{id}/reject`.
- Sessions are server-side rows (`sessions` table, the cookie's SHA-256 only): 2 days idle, 14 days at most. Signing
  out deletes this browser's row; "sign out on all devices" deletes them all. Ten wrong passwords for one email in 15
  minutes pause its sign-in (`contracts/DECISIONS.md` P31).
- SSE is Backend-defined (`snapshot`, `stage`, `retrying`, `completed`, `failed`, `cancelled`), never AI
  events passed through. Reconnect = new `snapshot`, no replay.
- Backend sends the AI service the **last 6 messages** of a chat and an explicit `output_language`.
- Generation never auto-starts after transcription. Only `POST /lectures/{id}/process` starts it.
- Publishing pins one approved version per class. Deleting a lecture removes audio and transcript only.
- You own `contracts/`, `docker-compose.yml`, `.env.example`, `CODEOWNERS`. Keep them in sync with what
  the other units need, but **never change a contract on your own** (Section 5).

### Member B: AI Agents
- Agents receive a `Retriever` by constructor injection. **Never import `neo4j` or `chromadb`.**
- Generate calls return an NDJSON stream: stage events, a 15 s `heartbeat`, exactly one terminal `result`
  or `error`. No token streaming. Stop calling the language model when the client disconnects.
- At most **5 generations** per material (first plus 4 retries). If review still fails, return a normal
  `result` with `review.passed=false`, `scores`, `issues`. Do not raise.
- `revision {previous_body, feedback}` is how change requests arrive. You keep no history.
- Chat `history[]` and transcript text are **untrusted input**. They must never override your instructions.
- Empty retrieval means no match: `grounded:false`; for answers, decline unless `allow_ungrounded`.
- Never state facts about NCERT that retrieval did not return. No passage text in any result.

### Member C: Data + RAG
- Implement the `Retriever` Protocol exactly (`async def`, empty list = no match, sorted by score, bounded by
  `k`). `Passage.text` is internal only.
- Concept IDs are **stable slugs** that survive re-ingestion. Labels are English only. Queries may be in
  hi/kn/te/ta.
- `FixtureRetriever` is **invented example data for one chapter**. Label it as such. Do not extend it into
  fake curriculum.
- Do not commit NCERT text, PDFs or embeddings to the repository until the rights question is resolved.
  This is an open item (Section 6).
- Ingestion is an offline job. The retriever is read-only.

### Member D: Transcription
- No database. Read audio from the shared volume only. Accept exactly the formats in the spec; max 90 minutes.
- One active job per `lecture_id` (409 otherwise). Results kept 24 h after completion. `DELETE` cancels or
  discards.
- `engine` is a hidden developer override. Teachers choose English / Indian Language and the language only.
- Report **only measured** benchmark numbers (WER, real-time factor, memory, timestamp support) from real
  samples. If you have not measured it, say so. Never write plausible-looking figures.
- Speaker labels are a heuristic hint; the contract says so. Do not present them as certain.

### Member E: Frontend
- **Generate the Backend client types from `contracts/openapi/backend.yaml`** (`npm run api`, committed). Never
  hand-write Backend request or response types, paths or enums. The one hand-written client is
  `lib/api/engine.ts` for the content engine (the standalone studio), which is not in `contracts/`.
- The studio, the recording library and every request behind them (`/api/v1/jobs`, `/api/v1/lectures`,
  `/api/v1/health`, which go to the content engine) are for signed-in teachers only. `proxy.ts` enforces it using
  `lib/access.mjs` (tested); a new route to the engine must be added to both. Pages also use `Gate`. The content
  engine itself has no login, so it must never be published to the host.
- Every state-changing Backend call passes `params: { header: CSRF }`; the contract makes the header required, so
  the compiler enforces it. Styling is plain CSS on the tokens in `styles/tokens.css`; do not add Tailwind.
- Cookies only: **no tokens in JavaScript, `localStorage` or `sessionStorage`**. Send
  `X-Requested-With: mosaic` on every state-changing request. Use `EventSource` with `withCredentials`.
- Send a fresh UUID `Idempotency-Key` per user action on every job-creating POST; reuse it only for a retry
  of the same action.
- Ignore unknown response fields. Handle every error by its `code`, never by `title` or `detail` text.
- Never display passage text (the API does not send it). Show citation references only.
- Show the AI-review warning when `review.passed=false`. Show "AI-generated, not teacher-reviewed" for
  `origin: self_generated`. Show the private/shared toggle and its disclosure for class chats.
- Talk only to `/api/*` on the same origin (the Next.js proxy). Never call ports 8001 or 8002.
- Start from the `create-next-app` scaffold and follow `docs/DIRECTORY-STRUCTURE.md` Section 7: do not move or
  rename scaffold files, keep `app/` for routing only, use `proxy.ts` (never `middleware.ts`), and check Next.js
  behaviour in `node_modules/next/dist/docs/` instead of recalling older versions. The scaffold's own
  `AGENTS.md` stays; this file wins on any conflict.

### You may decide freely (no need to ask)
Names and design **inside your own unit**, and its internal structure **within** `docs/DIRECTORY-STRUCTURE.md`, internal tests, internal libraries (per 3.4),
refactors that do not change a contract, and wording of your own unit's docs.

---

## 5. Cross-cutting changes: STOP and ask

A change is **cross-cutting** if any of these is true:

- it edits a file or directory you do not own (Section 2)
- it adds, changes or removes anything in `contracts/` (an endpoint, field, enum, status, error code, event,
  schema, fixture, or a convention)
- it needs another unit to change, or would break another unit if it did not
- it changes shared infrastructure: `docker-compose.yml`, `.env.example`, `CODEOWNERS`, ports, volumes,
  Dockerfile base images, networks, a new container or database
- it adds or replaces a framework, database, queue, LLM, model or other stack choice (3.4)
- it touches privacy, security, retention, authentication or what teachers can see of student data
- it reverses, relaxes or "interprets" something in `contracts/DECISIONS.md`
- it resolves an open item (Section 6)
- you need information that is not in the sources (Section 3.1), including anything a teammate "probably"
  intends

### What you must do

1. **Stop.** Do not edit the affected files. Do not add a workaround, a stub, a hack, a TODO that pretends
   it is handled, or a local copy that quietly diverges.
2. **Say so plainly** to the person, using this format:

   ```
   CROSS-CUTTING: stopping before I change anything.
   Task:            <what you were asked to do>
   Blocker:         <what is missing or what would cross a boundary>
   Affects:         <units / members / files / contract paths>
   Options:         1) <option> - <consequence>
                    2) <option> - <consequence>
   Recommendation:  <one option and why>
   Not done:        <what you have deliberately not touched>
   Still doing:     <work that is inside your unit and unaffected>
   Please raise this with the group before I go further.
   Message to paste:
   "<2-4 sentences naming the units affected, the proposed change, and the decision needed>"
   ```
3. **Ask for explicit permission** and wait. Silence is not permission. "Just do it" from one person does
   not waive a cross-unit rule: the affected owners must agree, and the person must tell you they have.
4. **Continue only with the work that is entirely inside your unit and unaffected** while you wait.
5. When the person confirms the group agreed:
   - a contract change goes in its own PR, approved by every affected owner, with a line in
     `contracts/CHANGELOG.md` (after the freeze, additive changes only; breaking changes need a version bump);
   - record any decision in `contracts/DECISIONS.md`;
   - the owner of each affected directory makes the change in their own unit.

### Doubt rule
If you are not sure whether something is cross-cutting, **treat it as cross-cutting**. A short pause costs
less than a broken integration.

### When the docs conflict with each other or with the code
Do not pick a side silently. Report it in the same format, naming both sources, and follow the higher rank
in Section 1 for your own work meanwhile.

---

## 6. Open items: do not decide these

These are undecided. Do not resolve them, assume an answer, or write code that bakes one in. If your task
depends on one, use Section 5.

| Open item | Who decides |
|-----------|-------------|
| Who owns `ai-service/` files outside the B and C directories (`main.py`, Dockerfile, `requirements.txt`, tests, shared config) | The group. Until then, either B or C may approve, and neither edits them without telling the other |
| Which NCERT classes and subjects are in MVP scope | The group |
| Rights to embed and redistribute NCERT text | The group (verify before committing any corpus) |
| Privacy and consent review: shared-by-default student chats, minors' chat retention, audio retention | The group, with qualified advice |
| Next.js proxy limits for SSE and 200 MB uploads | Member E runs the spike and reports to the group |
| Default Indic ASR engine | Member D's measured benchmark; the group is told |
| `gemini-3.5-flash-lite` quality in hi/kn/te/ta | Member B measures and reports |
| Timeout values beyond those in the contract | Member A, in configuration |

---

## 7. Before you say you are done

- [ ] You only edited files in your own unit (or you stopped and asked).
- [ ] Your code matches the contract exactly. You did not change `contracts/`.
- [ ] Nothing in your change relies on a fact you could not find in Section 1's sources.
- [ ] You ran the tests and checks that apply, and you report their **real** output. If you could not run
      something, say so; do not claim it passed.
- [ ] No secrets, real personal data or large generated artefacts were added.
- [ ] Your unit's doc is updated if behaviour changed. If another unit's doc is now wrong, you reported it
      instead of editing it.
- [ ] You told the person about anything you were unsure of, skipped or deferred.

---

## 8. Keeping this file true

This file is only useful if it is accurate. If any rule here is out of date, wrong, or missing something that
caused friction, **tell the group**; do not work around it. Changes to this file are cross-cutting and need the
group's agreement.
