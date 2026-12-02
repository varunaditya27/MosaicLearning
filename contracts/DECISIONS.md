<div align="center">

# Contract decisions

Every decision behind the contract, with its reason. Open items are listed as open.

</div>

Every decision below was made explicitly by the project owner. Nothing here is an assumption. Items
under Open are not decided yet.

## 1. Process

| # | Decision | Why |
|---|----------|-----|
| 1.1 | Contract = OpenAPI spec + JSON Schemas + fixtures. No mock servers, no CI. Conformance is each member's job, checked in PR review | The owner wants a spec every member follows, with no server setup. Prism cannot replay a timed NDJSON stream anyway |
| 1.2 | Consumers build their own test doubles from `fixtures/` | Shared example data prevents each consumer inventing its own |
| 1.3 | No fixed timeline. Work is organised in phases, each ending on exit criteria, not dates | Owner's instruction |

## 2. Transport, auth and identity

| # | Decision |
|---|----------|
| 2.1 | Frontend auth: httpOnly cookies for all requests including SSE |
| 2.2 | Frontend and Backend are same-origin through a Next.js `/api/*` proxy. CSRF: SameSite cookies plus a required custom header on state-changing requests |
| 2.3 | Internal services (AI 8001, Transcription 8002) have no auth; they are internal-network only and never exposed |
| 2.4 | Roles (student / teacher) are self-selected at signup and unverified. "Teacher-Approved" means approved by an account that chose the teacher role |
| 2.5 | Runtime IDs are opaque and prefixed; curriculum IDs are stable slugs |
| 2.6 | Errors: RFC 9457 problem+json with a stable `code`, shared by all services and the stream `error` event |
| 2.7 | `grade` = int 1-12; `subject` = slug validated against the graph |
| 2.8 | Conventions bundle accepted: OpenAPI 3.1, `/api/v1`, snake_case, ISO 8601 UTC, cursor pagination (20 / 100), unknown request fields rejected |

## 3. Generation (Backend <-> AI service)

| # | Decision |
|---|----------|
| 3.1 | Generation calls are synchronous HTTP returning a stream of NDJSON stage events |
| 3.2 | The stream emits stage events, a 15 s heartbeat, and exactly one terminal event (`result` or `error`). No token streaming |
| 3.3 | `output_language` is required on every generate call |
| 3.4 | `generate/lecture-materials` is one call returning N materials. Each material has its own review scores and its own versions in Backend, so a teacher can approve one and request changes on another |
| 3.5 | A change request reuses the same endpoint with an optional `revision {previous_body, feedback}` block. The AI service stays stateless. No separate `/regenerate` endpoint |
| 3.6 | Material bodies are typed JSON per format (explanation, notes, quiz, slides), with Markdown only inside text fields |
| 3.7 | If the Review Agent still fails after the maximum of 5 generations (the first plus 4 retries), the stream ends in a normal `result` with `review.passed=false`, scores and `issues[]`. The teacher (or the student) decides |
| 3.8 | Lecture with no matching curriculum concept: generate from the transcript alone, `grounded:false`, empty citations |
| 3.9 | `generate/answer` with no relevant retrieval: decline, say it is outside the loaded curriculum and suggest nearby concepts. The student may re-send with `allow_ungrounded:true` to get a general-knowledge answer |
| 3.10 | Citations are references only: `source_id, title, chapter, page_range, chunk_id`. No passage text crosses the API (NCERT rights are unresolved) |
| 3.11 | `POST /evaluate/content` is dropped from the MVP contract (no caller) |
| 3.12 | A client disconnect on a generation stream is treated as cancel; the AI service stops calling the language model |
| 3.13 | Curriculum names are English only. Search accepts queries in any supported language |
| 3.14 | `Retriever` (B <-> C) uses `async def` methods |
| 3.15 | Gemini is the language model for now, replacing Groq. The provider is chosen by `LLM_PROVIDER` and the model by `GEMINI_MODEL`; the default model is `gemini-3.5-flash-lite` (changed on 2026-11-29 by the project owner; it was `gemini-3.6-flash`). The Groq client code is kept but is not tested or tuned. Every flash model on the tested key has the same limits (1,048,576 input and 65,536 output tokens), so the choice rests on quality and reliability, not context size |

## 3a. Student Q&A

| # | Decision |
|---|----------|
| 3a.1 | Multi-turn. Backend sends the last 6 turns (3 Q/A pairs) as `history[]` to `generate/answer`; the cap is in the contract |
| 3a.2 | Conversations are persisted in Postgres (`conversations`, `messages`), with history endpoints and a history screen |
| 3a.3 | Each conversation has `visibility: class \| private`. A chat started in a class context is shared with that class's teacher by default; the student can switch it to private. Private chats are stored but no teacher endpoint ever returns them |
| 3a.4 | Teachers read class-visible chats read-only, with the student's display name (changed by P27; it was a stable per-class label such as "Student 7") |
| 3a.5 | A student can delete a conversation; it disappears for everyone, including the teacher. Account deletion cascades |
| 3a.6 | Analytics over chats is future scope and out of this contract |

## 4. Backend behaviour

| # | Decision |
|---|----------|
| 4.1 | Jobs: a Postgres `jobs` table is the source of truth; in-process background tasks run them. Backend restart marks running jobs `failed` with `retryable:true`. Backend runs exactly one uvicorn worker in the MVP, because in-process tasks and `POST /jobs/{id}/cancel` (which closes the AI connection) must live in the same process. Redis/worker queue can be added later with no contract change |
| 4.2 | Frontend SSE carries Backend-defined progress events (queued, stage, retrying, completed, failed), decoupled from AI stage names, with `Last-Event-ID` resume |
| 4.3 | `POST /jobs/{id}/cancel`; Transcription gets `DELETE /transcribe/{job_id}` |
| 4.4 | `Idempotency-Key` on job-creating POSTs; repeats within 24 h return the original job |
| 4.5 | No rate limits in the MVP. Language model limits surface as `rate_limited` errors. Accepted risk |
| 4.6 | Class codes: permanent, rotatable by the teacher (old code stops working, members stay), a student joins many classes and can leave, a teacher owns many classes, joining is instant, a class has a grade and subject |
| 4.7 | Publishing pins one approved version to the chosen class(es). Teachers can unpublish and republish a newer version. A change request after publishing creates a draft version that students do not see until approved |
| 4.8 | Student self-generated content is stored privately for that student, `origin: self_generated`, labelled AI-generated and not teacher-reviewed |
| 4.9 | A failed review on student content is shown with a "may contain errors" warning and a Regenerate button (same result object as the teacher path) |

## 5. Teacher-assisted lecture path

| # | Decision |
|---|----------|
| 5.1 | After transcription the teacher always confirms: sees transcript, quality flag and confidence, then picks formats, output language and class and presses "Generate materials" (`POST /lectures/{id}/process`). No auto-start |
| 5.2 | Teacher can edit the transcript with a full-text `PUT`. The original ASR output (segments, confidence) is kept alongside; the edited text has no segments |
| 5.3 | Upload limits: max 90 min and 200 MB, multipart, formats mp3, m4a, wav, ogg, flac, webm. Over-limit returns 413 problem+json |
| 5.4 | Audio is kept until the teacher deletes the lecture. `DELETE /lectures/{id}` removes audio and transcript only; generated and published materials stay |
| 5.5 | Hidden developer override for the Indic ASR engine (`engine`); teachers only choose English / Indian Language + the language. The default engine comes from the ASR benchmark |

## 6. Open

| Item | Notes |
|------|-------|
| Privacy / consent review | Shared-by-default student chats, no automatic expiry of minors' chats, indefinite audio retention (India's DPDP Act child-data provisions likely apply; needs qualified review) |
| Next.js proxy limits | SSE and 200 MB uploads through rewrites need a Phase 1 spike (Member E) |
| NCERT scope and rights | Which classes and subjects; rights to embed and redistribute the text |
| Embedding model | Multilingual model chosen by Member C in Phase 1 |
| Language model quality | `gemini-3.5-flash-lite` in hi/kn/te/ta, checked by Member B. Model availability and quota change, so the choice is re-checked against the key's model list |
| Timeouts | Only the stream timings in Section 7 (P14) are fixed; Backend picks others in configuration |

## 7. Accepted proposals (P1-P18)

Each filled a gap the earlier decisions left open. The project owner reviewed and accepted all 18 as drafted: P4, P9 and P6-P8 with P12 were each confirmed explicitly, and the rest as one bundle.

| # | Proposal | Where |
|---|----------|-------|
| P1 | CSRF header is `X-Requested-With: mosaic`, required on every POST/PUT/PATCH/DELETE, including login and register | backend.yaml |
| P2 | Cookies: `mosaic_session` (SameSite=Lax) and `mosaic_refresh` (SameSite=Strict, path `/api/v1/auth/refresh`). Superseded by P31: one cookie, no refresh cookie | backend.yaml |
| P3 | Passwords 8-128 characters; the email address is the unique login | backend.yaml |
| P4 | SSE: the first event is always a `snapshot`, and missed `stage` events are not replayed after a reconnect (`Last-Event-ID` is accepted but replay is not guaranteed). This is a simpler form of the "Last-Event-ID resume" in 4.2 | backend.yaml |
| P5 | Job statuses `queued, running, completed, failed, cancelled`; job types `generate, lecture_materials, revision, answer`; a job result always references stored entities | backend.yaml |
| P6 | `PUT/GET /context` replaces the earlier `/context/set` and `/context/get` | backend.yaml |
| P7 | `GET /lectures/{id}` replaces `/lectures/{id}/status` (one resource, with progress) | backend.yaml |
| P8 | `GET /teacher/reviews?status=pending` replaces `/teacher/pending-reviews` | backend.yaml |
| P9 | `/process` takes `class_id`, `output_language` and `formats`; the class supplies `grade` and `subject`. Publishing classes are chosen again at approval (`class_ids`) | backend.yaml |
| P10 | Generate requests carry explicit `grade` and `subject` next to `concept_id` | both |
| P11 | Added: `/curriculum/subjects` (source of subject slugs), `/health` on every service, `/users/me` (+ delete), `/jobs` list, `/content` list, class members endpoints | specs |
| P12 | Validation errors are HTTP 400, not FastAPI's default 422; Member A and B must override the default handler | all |
| P13 | Transcription: one active job per `lecture_id` (409 otherwise); results kept 24 h after completion; the service enforces the 90 min limit while processing | transcription.yaml |
| P14 | Generation stream: up to 5 generations (the first plus 4 retries); the 15 s heartbeat; caller read timeout of at least 45 s | ai-service.yaml |
| P15 | Review scores are six numbers from 0 to 1 plus `passed`; quiz types `mcq`, `true_false`, `short_answer`; `question_count` 1-20, default 5 | schemas |
| P16 | `search`, `browse` and `subjects` are bounded lookups, so they are exempt from cursor pagination | specs |
| P17 | A declined Q&A answer is a normal material (`declined: true`); asking again with `allow_ungrounded` is a new user message | specs |
| P18 | No timeout numbers beyond those above are fixed in the contract; Backend picks them in configuration | n/a |
| P19 | The slides body is the shape the studio generates: `deck_title` and, per slide, `title`, `bullets`, `explanation`, `example`, `question`, `answer` (empty string when absent). `speaker_notes` is removed | schemas |
| P20 | Added `POST /teacher/submissions`: finished studio output enters the teacher's review queue. The Backend fetches the materials from the generation service by job id, so a client cannot forge the AI review result | backend.yaml |
| P21 | Until the AI service exists, the Backend uses the content engine as its generation service. A revision is a content-engine job with `revision {previous_body, feedback}`. If a revision job fails, the review returns to `pending` with the feedback kept, so the teacher can ask again | backend.yaml |
| P22 | A slide deck's PDF is copied from the generation service into the Backend's own volume when the material is submitted or revised, and served by `GET /content/{content_id}/pdf` with the access rules of `getContent`. The generation service's own link is temporary and unreachable to students. If the copy fails the link is dropped and the deck is still accepted | backend.yaml, generated-content.json |
| P23 | `POST /teacher/submissions` takes only `job_id`. What the material was made from is read from the generation service's job, so a client cannot change the text a later revision regenerates from. One job can be sent once: the database refuses a second content item for the same teacher, job and format, and a race returns 409 `conflict` | backend.yaml |
| P24 | Finished studio output is saved as `draft` reviews as soon as the job completes, so the Backend has a record even if the generation service restarts. Drafts are left out of review lists and never shown to students. `POST /teacher/submissions/{job_id}/send` moves them to `pending`; `DELETE /teacher/submissions/{job_id}` removes them while they are all still drafts. Saving the same job again returns what was saved (200) | backend.yaml |
| P25 | Quiz tries are saved: `POST /content/{content_id}/quiz-attempts` (student), `GET` of the same path (the student's own tries, newest first) and `GET /teacher/materials/{content_id}/quiz-attempts` (the owner, with student names and typed answers). Every try is kept, the server scores it, and a typed answer (at most 1,000 characters) is saved but not scored. Teachers see named answers by the project owner's decision, so the student screen tells students their teacher can see their answers | backend.yaml |
| P26 | Slides are a visual walkthrough plus practice, not a third copy of the notes and the explanation. Each slide has an optional `layout` (claim, flow, compare, formula, example, diagram, check) and a `visual` holding what that layout draws. The original text fields stay required and are filled from the layout, so a viewer that does not know layouts still shows something sensible. Slides also carry facts and a watch-out and the deck grows with the lecture, up to 18 slides, so the deck is informative without repeating the notes. Added in place, additive only | generated-content.json |
| P27 | Teachers see the student's display name on class-visible chats (`TeacherConversation.student_name` replaces `student_label`). Asked for by the project owner. Private chats are still never shown to a teacher, and the student is told before a class chat starts that their teacher sees it with their name |
| P28 | The AI service implements `/curriculum/*` and `/generate/answer`. Embeddings are local (Qwen3-Embedding-0.6B); the curriculum graph is written by hand from the textbooks. The other `/generate/*` endpoints stay on the content engine (P20, P21) |
| P29 | Lectures go through the Backend: it records which teacher owns each lecture and passes the work to the content engine, which keeps the audio and transcripts and talks to the transcription service. A teacher lists and changes only their own lectures. `Lecture` carries three optional studio fields (`speakers_detected`, `generation_job_id`, `results_save_failed`) and the upload takes an optional `speaker_detection`. The studio's own steps on a lecture (generate, saved result files) stay on the content engine. `/lectures/{id}/process` makes one pending review per format with `lecture_id` set; studio results sent to review are linked to their lecture too |
| P30 | Superseded by P31. Signing out ends every session of that person, on every device. Each user has a session number that every session and refresh cookie carries; `POST /auth/logout` raises it, so any copy of an earlier cookie stops working at once. Still no server-side session table. The cost is that signing out on one device signs out the others too |
| P31 | Sessions are kept on the server (supersedes the cookie part of P2 and all of P30). Signing in makes a random 256-bit token; the browser holds it in one cookie, `mosaic_session` (httpOnly, Secure, SameSite=Lax, path `/`), and the `sessions` table holds only its SHA-256, one row per browser. A session ends after 2 days unused or 14 days in all, checked on the server. `POST /auth/logout` deletes this browser's row, so a copied cookie stops working and other browsers stay signed in; `POST /auth/logout-all` deletes every row of the person. There is no refresh cookie and no `/auth/refresh`. After 10 wrong passwords for one email within 15 minutes, sign-in for that email is paused (429 `rate_limited`). Counted per email because every request reaches the backend through the frontend proxy; the cost is that someone can pause a known email for 15 minutes. Password length rules stay as in P3, by the project owner's choice |
| P32 | Mira's middle tier (supersedes the re-send in 3.9). The Backend now defaults `allow_ungrounded` to true: when the textbook has nothing, Mira gives a short answer to a school science or mathematics question, says it is not from the textbook and returns `grounded: false`; any other question is declined. An answer that names no passage the search returned has no citations and is `grounded: false`, instead of citing every passage | the project owner, 2026-12-02 |
| P33 | The AI service's health check tells the truth: it asks Neo4j and ChromaDB, answers 503 with `status: degraded` and which one is down, and compose runs it as the container health check. The content engine keeps its jobs in a named volume (`engine-jobs`), so a restart keeps finished jobs and fails interrupted ones as retryable. `tools/backup.sh` saves the database and uploaded files; the curriculum stores are rebuilt by ingestion | the project owner, 2026-12-02 |
| P34 | Where material is made, as built. The AI service writes material from a concept, material from a lecture (`/generate/lecture-materials`) and every revision; this replaces the revision path of P21 and the content-engine part of P29's lecture processing. The content engine keeps lecture audio and transcripts, the studio and the slide PDF drawing. The engine has no sign-in and trusts the `X-Mosaic-Teacher` header, which only the web app's proxy and the Backend set; the proxy removes any such header from browsers and refuses `/api/v1/render/*`. Each teacher sees only their own jobs and lectures there | the project owner, 2026-12-02 |
| P35 | Narration in Hindi, Kannada, Telugu and Tamil is spoken by a service of its own (`speech-service/`, Indic Parler-TTS, voices Divya, Anu, Lalitha and Jaya), chosen after a listening test on 2026-12-02; Kokoro keeps English. Only the content engine calls it (`SPEECH_SERVICE_URL`); its API is not in `contracts/`. It gives no word timings, so scene parts appear evenly across the narration. The engine's rule that animation and narrated video are English only is removed | the project owner, 2026-12-02 |
| P36 | The narration word limits of a video plan are the English ones (260 to 700) scaled by each language's measured speaking rate, and the cell picture names its parts in the video's language. The speaking pace of the voice is unchanged. Not a contract change | the project owner, 2026-12-02 |
