<div align="center">

# Backend API

The primary HTTP interface: users, content, jobs and the teacher's review.

</div>

## Overview

The Backend API Service is the primary HTTP interface for the Mosaic platform. It handles 
user authentication, content management, job orchestration, and coordinates between frontend, 
AI Service, and Transcription Service.

## Current state

A first slice is built in `backend/` and matches `contracts/openapi/backend.yaml` for these endpoints: health;
register, login, logout, logout on all devices and `users/me` (get and delete); create, list and join classes, rotate a code, list and
remove members, list a class's materials; get one content item; list and get teacher reviews, approve a review,
unpublish a material; the learning context (`GET`/`PUT /context`); `/curriculum/*` (passed through to the AI service for
any signed-in user); conversations and messages with Mira, and the teacher's read-only list of class chats with each
student's name (P27); the content list and version history; the job list and cancel; `/generate/explanation`, `/notes`,
`/quiz` and `/slides` (one concept, made by the AI service: a student's copy is `self_generated` and theirs alone, a
teacher's gets a `pending` review); `/lectures/*` (the backend records each lecture's owner, has the content engine keep the audio and
transcript, and sends the transcript to the AI service for the materials, P29). `GET /jobs/{job_id}/stream` sends `snapshot`, `stage` and one of `completed`, `failed`
or `cancelled`; there is no `retrying` event, because neither job type retries.

A question to Mira is an `answer` job: the backend stores the message, then a thread of its own process sends the last 6
messages to the AI service's `/generate/answer`, writes each stage to the job row, and stores Mira's reply. Cancelling
sets the job to `cancelled`; the thread sees it on the next event and closes the stream, which stops the AI service. A
cancelled revision hands the review back to the teacher.

Also built, on top of the first slice: `POST /teacher/submissions` (finished studio output is saved as drafts), `.../send` and `DELETE` on the same path,
`POST /teacher/reviews/{id}/reject` (ask for changes, which starts a revision job) and `GET /jobs/{id}/status` and
`/result`. Every revision is made by the AI service (`app/clients/ai.py`); the content engine (`app/clients/engine.py`) supplies finished studio jobs, lecture audio and transcripts, and slide PDFs. Each call to the engine carries the signed-in teacher's id in `X-Mosaic-Teacher`.

How material gets in. A teacher generates in the studio. As soon as the job finishes, the studio calls
`POST /teacher/submissions` with only the job id. The backend fetches the materials and what they were made from
(transcript, grade, subject, language) from the engine itself, keeps the text ones (videos are skipped), and creates
content, a first version and a `draft` review for each. Saving the same job again returns what was saved. Drafts are not
in the review queue and students never see them. "Send to my review queue" calls `POST /teacher/submissions/{job_id}/send`,
which makes them `pending`. "Delete results" calls `DELETE /teacher/submissions/{job_id}`, which removes the drafts while
none has been sent. The source is stored with the content. The database allows one content item per teacher, job and format.

Slide PDFs. The engine's PDF link is temporary. When a deck is saved or revised, the backend copies the PDF into its own
volume (`MATERIALS_DIR`, the compose volume `material-files`) and `GET /content/{id}/pdf` serves it with the same access
rules as `GET /content/{id}`. If the copy fails, the deck is kept without a PDF link.

Quiz tries. When a student presses "Check answers" on a shared quiz, the page calls
`POST /content/{id}/quiz-attempts` with what was picked or typed. The backend scores it against the version the student
was given (multiple choice and true or false are scored; typed answers are saved, at most 1,000 characters, and not
scored) and keeps every try. `GET` on the same path lists the student's own tries. The teacher who owns the quiz reads
the tries of students in their own classes, with names and typed answers, from `GET /teacher/materials/{id}/quiz-attempts`
(shown as "Student answers" on an approved quiz). The student screen says their teacher can see their answers. This
exposes minors' answers to their teacher; it was chosen by the project owner and is not covered by the group's open
privacy review.

How changes work. "Ask for changes" marks the review `changes_requested` and starts a revision job in a thread of the
backend process. The thread asks the AI service to rewrite that one material with the previous version and the feedback,
then stores a new version (`source: revised`, with the feedback) and a new `pending` review. If the job fails, the review
returns to `pending` and the job carries the error, so the teacher can ask again. On restart, jobs still running are
failed as retryable. The development seed inserts three example materials, with a short invented source, so the
screens have something to show. Decisions taken while building it:

| Topic | Choice |
|---|---|
| Sessions | Server-side (P31). Signing in makes a random token; the browser keeps it in one httpOnly cookie, `mosaic_session`, and the `sessions` table keeps only its SHA-256, one row per browser. A session ends after 2 days unused or 14 days in all (`SESSION_IDLE_HOURS`, `SESSION_MAX_DAYS`). Signing out deletes the row, so a copied cookie dies with it; `POST /auth/logout-all` deletes every row of the person. Ten wrong passwords for one email in 15 minutes pause its sign-in with 429 `rate_limited` and `Retry-After`. A password hash made with older Argon2 settings is replaced at the next sign-in |
| Passwords | Argon2 hashes. An unknown email costs the same time as a wrong password, and both give the same message |
| Database access | Synchronous SQLAlchemy sessions, one per request; plain `def` endpoints run in FastAPI's thread pool |
| Cursors | Opaque base64 of the last id. Ids are ULIDs, so they sort by creation time and serve as the sort key |
| Not-the-owner answers | A class that does not exist is 404; a class that exists but is not yours is 403 |
| Email check | Reserved names such as `.test` are allowed (`email_validator.TEST_ENVIRONMENT`), so the demo accounts can end in `.test` |
| Slides | The contract's slides body is the studio's shape (`deck_title`, and per slide `title`, `bullets`, `explanation`, `example`, `question`, `answer`). A slides PDF link from the engine is dropped when stored, because it points at temporary files |

Run it, and the fixed development passwords, are in [`DEV-CREDENTIALS.md`](DEV-CREDENTIALS.md).

## Purpose

Who uses it? Frontend application and internal services  
What it does? User management, content storage and versioning, job orchestration, teacher review workflow  
Why separate? Clear separation between user-facing API and AI processing  

## Architecture

<p align="center"><img src="diagrams/backend-api.svg" alt="The frontend calls the backend over HTTP and server-sent events. The backend calls the AI service for the curriculum, answers and material, and the content engine for studio results and lectures, and reads and writes PostgreSQL." width="100%"></p>

Backend does not access Neo4j or ChromaDB. All curriculum queries go through the AI service.

Responsibilities
- User authentication (JWT in httpOnly cookies; same-origin via the Next.js proxy)
- Learning context management
- Content storage and versioning
- Job orchestration (Postgres `jobs` table + in-process tasks), SSE streaming, cancellation, idempotency
- Teacher review workflow
- Curriculum queries (proxied to AI service)
- Class management (class codes)
- Student Q&A conversations (history, class/private visibility)
- Content approval and publishing
- Integration with AI Service
- Integration with Transcription Service

## API Summary

> `contracts/openapi/backend.yaml` is the authority (53 operations). This is a map of it. Conventions and
> decisions: `contracts/README.md`, `contracts/DECISIONS.md`.

Cross-cutting: cookie auth (`mosaic_session`), `X-Requested-With: mosaic` on every state-changing request,
cursor pagination `{items, next_cursor}`, `Idempotency-Key` on job-creating POSTs, errors as problem+json with a stable `code`.

### Auth and account
```
POST   /api/v1/auth/register            # role: student | teacher (unverified)
POST   /api/v1/auth/login
POST   /api/v1/auth/logout
POST   /api/v1/auth/refresh
GET    /api/v1/users/me
DELETE /api/v1/users/me                 # cascades to chats, content, lectures, owned classes
```

### Learning context (student)
```
GET /api/v1/context
PUT /api/v1/context                     # {grade, subject, language}
```

### Classes
```
POST   /api/v1/classes                  # teacher; returns a 6-char join code
GET    /api/v1/classes                  # owned (teacher) or joined (student)
POST   /api/v1/classes/join             # student; instant, idempotent
POST   /api/v1/classes/{class_id}/rotate-code
GET    /api/v1/classes/{class_id}/members          # owning teacher
DELETE /api/v1/classes/{class_id}/members/{user_id}  # teacher removes, or a student leaves
GET    /api/v1/classes/{class_id}/materials        # pinned published versions
```

### Curriculum (read-only, proxied to the AI service)
```
GET /api/v1/curriculum/subjects?grade=
GET /api/v1/curriculum/browse?grade=&subject=
GET /api/v1/curriculum/search?q=&grade=&subject=&limit=
GET /api/v1/curriculum/concepts/{concept_id}
```

### Self-learning generation (jobs)
```
POST /api/v1/generate/{explanation|notes|quiz|slides}   # {concept_id, grade, subject, output_language}; returns a job
GET  /api/v1/jobs?status=
GET  /api/v1/jobs/{job_id}/status
GET  /api/v1/jobs/{job_id}/result       # references stored content, not the content itself
GET  /api/v1/jobs/{job_id}/stream       # SSE: snapshot, stage, retrying, completed | failed | cancelled
POST /api/v1/jobs/{job_id}/cancel
```
Student Q&A goes through Conversations, not a separate generate endpoint.

### Content
```
GET /api/v1/content                      # the caller's own content (filters: origin, format, lecture_id)
GET /api/v1/content/{content_id}         # owner: latest or ?version_id; student: the pinned published version
GET /api/v1/content/{content_id}/versions
```

### Lectures (teacher)
```
POST   /api/v1/lectures/upload           # multipart audio (<= 90 min, <= 200 MB) + model + language [+ hidden dev engine]
GET    /api/v1/lectures
GET    /api/v1/lectures/{lecture_id}     # status + progress
DELETE /api/v1/lectures/{lecture_id}     # audio + transcript only; materials stay
GET    /api/v1/lectures/{lecture_id}/transcript
PUT    /api/v1/lectures/{lecture_id}/transcript   # edit or paste; original ASR output kept
POST   /api/v1/lectures/{lecture_id}/process      # teacher confirms: class_id + output_language + formats; returns a job
```
Transcription never auto-starts generation.

### Teacher review and publishing
```
GET  /api/v1/teacher/reviews?status=pending
GET  /api/v1/teacher/reviews/{review_id}
POST /api/v1/teacher/reviews/{review_id}/approve   # {class_ids}; pins this version in those classes
POST /api/v1/teacher/reviews/{review_id}/reject    # {feedback}; starts a revision job
POST /api/v1/teacher/materials/{content_id}/unpublish   # {class_ids}
```

### Conversations (student Q&A)
```
POST   /api/v1/conversations             # visibility defaults: class if class_id given, else private
GET    /api/v1/conversations
GET    /api/v1/conversations/{id}
PATCH  /api/v1/conversations/{id}        # change visibility
DELETE /api/v1/conversations/{id}        # removes it for everyone, including the teacher
GET    /api/v1/conversations/{id}/messages
POST   /api/v1/conversations/{id}/messages   # {text, output_language, allow_ungrounded?}; returns a job
GET    /api/v1/teacher/classes/{class_id}/conversations                           # class-visible only, with the student's name
GET    /api/v1/teacher/classes/{class_id}/conversations/{id}/messages
```
Backend sends the AI service the last 6 messages. Chats started in a class are shared with that class's teacher by default; private chats are never returned by any teacher endpoint. Teachers see the student's display name (P27); the student is told before a class chat starts.

### Ops
```
GET /api/v1/health
```

## Quick Start

### Local Setup
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Set environment
export DATABASE_URL="postgresql://user:pass@localhost:5432/mosaic_db"
export AI_SERVICE_URL="http://localhost:8001"

# Run
uvicorn app.main:app --reload --port 8000
```

### Docker
```bash
docker-compose up backend
# Not published to the host: the web app reaches it through its proxy at http://localhost:3100/api
```

## Database Schema

Key Tables

| Table | Purpose |
|-------|---------|
| `users` | Student/teacher accounts |
| `sessions` | Auth sessions (httpOnly cookies, refresh) |
| `learning_contexts` | Student learning context |
| `generated_content` | AI-generated materials |
| `generated_content_versions` | Version history |
| `teacher_reviews` | Approval workflow |
| `approved_materials` | Published content (pinned approved version per class) |
| `jobs` | Job state: status, stage, result reference, error |
| `conversations` | Student Q&A chats (`visibility`: class or private) |
| `messages` | Chat turns |
| `lecture_uploads` | Teacher lectures |
| `lecture_transcripts` | Original ASR output plus the teacher's edited text |
| `classes` | Teacher classes with join codes |
| `class_members` | Student membership in classes |

Versioning Pattern: All content changes create new versions. Teachers can see full history.

The file layout of `backend/` is in `docs/DIRECTORY-STRUCTURE.md` Section 4.

Full column-level schema is owned by Member A and will live next to the Alembic migrations (`backend/`).

## Key Patterns

### Async Job Pattern
1. Frontend submits task (with an `Idempotency-Key`) → Backend
2. Backend inserts a `jobs` row, starts an in-process task and returns `job_id`
3. The task holds the streaming connection to the AI service and writes progress to the row
4. Frontend polls `GET /jobs/{job_id}/status` or follows SSE. A reconnecting stream always starts with a `snapshot` of the current state; missed stage events are not replayed
5. Job completes → `GET /jobs/{job_id}/result`
6. `POST /jobs/{job_id}/cancel` closes the AI connection, which stops generation
7. If Backend restarts mid-job, running jobs are marked `failed` with `retryable: true`
8. Backend runs exactly one uvicorn worker in the MVP, so tasks and cancel share a process

### Teacher Review Workflow
1. AI generates content (a new version is stored)
2. Backend presents it to the teacher
3. Teacher approves (and publishes to class(es)) or requests changes with feedback
4. If changes: Backend calls the same AI endpoint with a `revision` block (previous body + feedback); a new version is stored
5. Approval pins that version → visible to students in the selected class(es)
6. A change request after publishing creates a draft version that students do not see until approved; the teacher can unpublish at any time
7. If the Review Agent still failed after retries, the version carries `review.passed=false` and a warning; the teacher decides

### Curriculum Context Flow
1. Learner's context known (grade, subject, language)
2. Backend sends concept + context to the AI Service
3. AI Service queries Neo4j/ChromaDB and generates a grounded response
4. Backend maps the AI service's stage events to its own SSE progress events and stores the result

## Technology Stack

- Framework: FastAPI
- Language: Python 3.11+
- ORM: SQLAlchemy
- Database: PostgreSQL
- Server: Uvicorn
- Async: Native FastAPI async/await

## Development Setup

Settings are read from the environment or `backend/.env` (`app/config.py`): `DATABASE_URL`, `SECRET_KEY`,
`SESSION_IDLE_HOURS`, `SESSION_MAX_DAYS`, `LOGIN_FAILURES_ALLOWED`, `LOGIN_FAILURE_WINDOW_MINUTES`, `COOKIE_SECURE`, `ENGINE_URL`, `AI_SERVICE_URL`, `MATERIALS_DIR`, `JOB_POLL_SECONDS`, `JOB_TIMEOUT_SECONDS`. The defaults suit local development and are listed in
[`DEV-CREDENTIALS.md`](DEV-CREDENTIALS.md). The backend never calls the transcription service; the content engine does.

Database Initialization
```bash
alembic upgrade head
python -m app.seed_demo   # development only: an invented school (add --reset to start it again)
```

Running Tests
```bash
python -m pytest   # needs the compose db service running
```

## Deployment

Docker
```dockerfile
FROM python:3.11-slim
# ... build steps ...
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Environment (docker-compose.yml):
```yaml
backend:
  environment:
    DATABASE_URL: postgresql://...
    STORAGE_PATH: /storage
    AI_SERVICE_URL: http://ai-service:8001
```

## Integration Points

### Calls AI Service
- `POST /generate/{explanation,quiz,notes,slides,answer}` and `POST /generate/lecture-materials` — streamed stage events, final result (Backend holds the connection)
- `GET /curriculum/subjects`, `/curriculum/context/{concept_id}`, `/curriculum/search`, `/curriculum/browse` — proxied for the frontend

### Calls Transcription Service
- Writes audio to the shared volume, then `POST /api/v1/transcribe` with the file path
- `GET /api/v1/transcribe/{job_id}` — Check status
- `GET /api/v1/transcribe/{job_id}/result` — Get transcript, then store it in PostgreSQL
- `DELETE /api/v1/transcribe/{job_id}` — Cancel

### Reads/Writes PostgreSQL
- All user, content, and review data
- Full versioning and audit trail

## For Backend Developers

Phase 1
- [ ] FastAPI project scaffold
- [ ] PostgreSQL schema + migrations
- [ ] User/auth endpoints
- [ ] Learning context endpoints
- [ ] Class + join-code endpoints
- [ ] Database connection pooling

Phase 2 
- [ ] Content generation job endpoints
- [ ] Job queue logic
- [x] SSE streaming setup (revision jobs)
- [ ] Calls to AI Service
- [ ] Calls to Transcription Service

Phase 3 
- [ ] Student conversations + visibility rules (class / private)
- [ ] Lecture lifecycle (edit transcript, process, delete)
- [ ] Teacher review endpoints
- [ ] Content approval workflow
- [ ] Publishing logic (class visibility)
- [ ] Curriculum proxy to AI service (search, browse, context)

<div align="center">

## API Reference

Interactive docs (Swagger) at `/docs` when you run the backend directly with `uvicorn`, as in the commands above. In Docker the backend is not published

System context: See `ARCHITECTURE.md`

</div>
