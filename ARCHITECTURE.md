<div align="center">

# Architecture

How the system fits together, and why it is built this way. The design is settled; not every service is built yet.

</div>

## Table of Contents

1. [Architectural Overview](#1-architectural-overview)
2. [Technology Stack](#2-technology-stack)
3. [Data Architecture](#3-data-architecture)
4. [Service Architecture](#4-service-architecture)
5. [Development Sequence](#5-development-sequence)
6. [Deployment Model](#6-deployment-model)
7. [Team Organization](#7-team-organization)
8. [Key Decisions & Rationale](#8-key-decisions--rationale)

## 1. Architectural Overview

### Core design: three services, the content engine and the speech service

Mosaic Learning uses three services (the backend API, the AI agent service and the transcription service), designed so a team can work in parallel and each concern stays separate. A fourth, the content engine, began as a standalone studio and still makes material from lectures, which it sends to the transcription service (`contracts/DECISIONS.md` P20, P29). A fifth, the speech service, speaks the narration of videos in Hindi, Kannada, Telugu and Tamil and is called only by the content engine (P35):

<p align="center"><img src="docs/diagrams/architecture.svg" alt="The frontend talks to the backend over REST and server-sent events, and its studio talks to the content engine. The backend keeps its data in PostgreSQL and calls the AI service and the content engine. The AI service queries Neo4j for concepts and retrieves textbook passages from ChromaDB; the content engine sends lectures to the transcription service and narration text to the speech service." width="100%"></p>

Backend never queries Neo4j or ChromaDB directly. Curriculum browse/search goes through the AI service.

### Why separate services

| Service | Purpose | Independence |
|---------|---------|---------------|
| Backend API | User interactions, content management, orchestration | Handles all user-facing APIs |
| AI Agent Service | Agentic generation, language model calls, evaluations | Can be slow/resource-intensive without blocking API |
| Transcription Service | Speech-to-text, speaker diarization | Can scale independently, flexible ASR models |
| Content engine | The studio: material and videos from a lecture, lecture audio and transcripts | Kept apart from the AI service, so the studio works on its own |
| Speech service | Narration for videos in Hindi, Kannada, Telugu and Tamil (Indic Parler-TTS) | Needs its own old library versions, and the graphics card only while it speaks (`speech-service/README.md`) |

This structure gives the team four things:

- Parallel work: each unit owner works independently.
- Fault isolation: one service being down does not block the others.
- Flexible scaling: the resource-heavy services scale separately.
- Technology flexibility: an implementation can be swapped without redesigning the rest.

## 2. Technology Stack

### Frontend
- Framework: Next.js 16 (App Router, created with `create-next-app` defaults; layout in `docs/DIRECTORY-STRUCTURE.md`)
- Language: TypeScript
- UI Library: React 19
- Styling: plain CSS design system in `frontend/styles/` (tokens, tile colours, motion)
- HTTP Client: typed client for the backend, with types generated from `/contracts` (openapi-typescript, openapi-fetch)
- Streaming: SSE (Server-Sent Events) for real-time progress

### Backend Services
- Framework: FastAPI (every Python service)
- Language: Python 3.11+
- Database Driver: SQLAlchemy (PostgreSQL), Backend only
- Graph Client: Neo4j Python driver, AI service only
- Vector Store: Chromadb Python client, AI service only
- HTTP Client: Httpx
- Server: Uvicorn

### Data Layer
- Relational: PostgreSQL 16 (users, content, sessions, approvals)
- Graph: Neo4j 5.26 LTS (curriculum knowledge graph)
- Vector: ChromaDB 0.4+ (educational content embeddings)
- Storage: Local filesystem (lecture audio). Generated content is typed JSON in PostgreSQL

### AI/LLM
- Language model: Gemini, with `gemini-3.5-flash-lite` the default (chosen by the project owner on 2026-11-29; the free tier allows 15 requests a minute per model). The provider is chosen by `LLM_PROVIDER` and the model by `GEMINI_MODEL`. The Groq client is kept but not tested (decision 3.15 in `contracts/DECISIONS.md`)
- ASR Models: faster-whisper large-v3 (English); IndicConformer-600M / IndicWhisper / AudioX-South (Indian languages, default chosen by benchmark)
- Diarization: pyannote.audio
- Embeddings: `Qwen/Qwen3-Embedding-0.6B`, run locally on the graphics card (for ChromaDB), with IndicTrans2 translating Hindi, Kannada, Telugu and Tamil questions to English first (`docs/AI-SERVICE.md`)

### DevOps
- Containerization: Docker
- Orchestration: Docker Compose (MVP)
- Environment: Python venv
- Package Manager: pip

## 3. Data Architecture

### PostgreSQL Schema (Relational)

Core Tables:
- `users` — Student and teacher accounts (role chosen at signup, unverified)
- `sessions` — Auth sessions with expiry (httpOnly cookies)
- `learning_contexts` — Student's grade, subject, language, curriculum
- `lecture_uploads` — Teacher lecture metadata and audio paths
- `lecture_transcripts` — Original ASR output (segments, confidence) plus the teacher's edited text
- `classes`, `class_members` — Teacher classes and student membership (join by code)
- `generated_content` — AI-generated materials (notes, quizzes, slides, etc.)
- `generated_content_versions` — Full version history
- `jobs` — Generation job state (status, stage, result reference, error); source of truth for `/jobs/*` and SSE resume
- `conversations`, `messages` — Student Q&A history; each conversation is `class` (shared with the class teacher, with the student's name; P27) or `private`
- `teacher_reviews` — Teacher approval/rejection workflow
- `approved_materials` — Published materials for students (visible to the class they were published to)

Key Principle: Full audit trail and versioning. Teachers can see history of all changes.

See `docs/BACKEND-API.md` (Database Schema). The column-level schema is owned by Member A.

### Neo4j Graph (Curriculum Knowledge)

Node Types:
- `Subject` — Science, Math, Languages, etc.
- `Chapter` — Major sections of curriculum
- `Topic` — Specific topics within chapters
- `Concept` — Individual concepts (Photosynthesis, Fractions, etc.)

Relationship Types:
- `CONTAINS` — Structural hierarchy
- `PREREQUISITE` — Required prerequisite knowledge
- `RELATED_TO` — Concepts related across topics
- `CROSS_SUBJECT_LINK` — Connections between subjects

Key Principle: Graph is foundational. Every AI interaction starts with graph queries 
to determine: "What is relevant and appropriate for this learner?"

See `docs/AI-SERVICE.md` (Neo4j Curriculum Graph) for query examples.

### ChromaDB (Vector Embeddings)

Collections:
- `ncert_textbooks` — Educational source material (vectorized)
- `teacher_materials` — Approved teacher resources (future)
- `lecture_transcripts` — Transcribed lectures (future)

Embedding Strategy: 
- Chunk documents into semantically meaningful segments
- Translate Indian-language questions to English with IndicTrans2, then embed them with Qwen3-Embedding-0.6B (students query in Hindi/Kannada/Telugu/Tamil against English textbook text; measured in `docs/AI-SERVICE.md`)
- Index with ChromaDB for semantic retrieval
- Store metadata (source, page, confidence) with vectors

Key Principle: Vectors ground AI output in actual educational content. No fabrication.

## 4. Service Architecture

### Backend API Service (FastAPI)

Responsibilities:
- User authentication & session management (server-side sessions, one httpOnly cookie)
- Learning context management
- Content storage, versioning and reads
- Job orchestration (queuing generation tasks)
- Transcription job submission
- Curriculum queries (proxied to the AI service; no direct Neo4j access)
- Class management (class codes) and teacher review workflow
- Content approval and publishing
- SSE stream setup for progress updates

API structure under `/api/v1/`:

| Path | Purpose |
|---|---|
| `/auth/` | Register, login, logout, logout on all devices |
| `/users/me` | Current user, account deletion |
| `/context/` | Learning context setup |
| `/classes/` | Class creation and join by code |
| `/content/` | Content management |
| `/generate/` | Submit generation jobs (explanation, quiz, notes, slides) |
| `/jobs/` | Job status, results, stream, cancel |
| `/conversations/` | Student Q&A chats and history |
| `/lectures/` | Lecture upload, transcript, materials generation |
| `/curriculum/` | Subjects, browse, search, concept context (proxied to the AI service) |
| `/teacher/` | Teacher review workflow |

See `docs/BACKEND-API.md` for complete API reference.

### AI Agent Service (FastAPI)

Responsibilities:
- Language model API integration (Gemini)
- Agentic generation pipeline:
  1. Curriculum Agent — Extract relevant concepts
  2. Teaching Agent — Determine teaching strategy
  3. Content Agent — Generate educational material
  4. Review Agent — Evaluate quality
- Prompt management for all agents
- Neo4j graph queries and ChromaDB retrieval (sole accessor of both)
- Streams stage-progress events to the Backend
- Response caching (where applicable)

API structure under `/api/v1/` (internal, called by the backend only):

| Path | Purpose |
|---|---|
| `/generate/explanation` | Generate a concept explanation |
| `/generate/quiz` | Generate quiz questions |
| `/generate/notes` | Generate study notes |
| `/generate/slides` | Generate a slide outline |
| `/generate/answer` | Answer a student question, grounded in the curriculum |
| `/generate/lecture-materials` | Materials from a lecture transcript |
| `/curriculum/subjects` | Subjects in the graph |
| `/curriculum/context/{concept_id}` | What the graph says about one concept |
| `/curriculum/sources/{source_id}` | A textbook source, and its PDF at `/curriculum/sources/{source_id}/pdf` |
| `/health` | Whether the service, Neo4j and ChromaDB are up |
| `/curriculum/search` | Topic search (proxied by the backend) |
| `/curriculum/browse` | Browse by subject and chapter (proxied by the backend) |

See `docs/AI-SERVICE.md` for complete details.

### Transcription Service (FastAPI)

Responsibilities:
- Reads audio from the shared volume (written by Backend)
- ASR model selection (`english` or `indic`, chosen by teacher toggle)
- Speech-to-text conversion
- Speaker diarization (separate speakers)
- Confidence score generation
- Metadata extraction (duration, detected languages, etc.)
- Error handling and quality flagging
- Reads audio from the shared volume; returns results over HTTP (no database access)

API structure under `/api/v1/` (internal, called by the backend only):

| Path | Purpose |
|---|---|
| `POST /transcribe` | Submit a transcription job |
| `GET /transcribe/{job_id}` | Check job status |
| `GET /transcribe/{job_id}/result` | Get the transcript |
| `DELETE /transcribe/{job_id}` | Cancel or discard |

See `docs/TRANSCRIPTION-SERVICE.md` for complete details.

## 5. Development Sequence

This is the plan the project started with. All units are now built and run together; what is still open is in [`docs/KNOWN-LIMITS.md`](docs/KNOWN-LIMITS.md).

### Phase 0: Contract
Gate for everything else

- `/contracts` OpenAPI + schemas + fixtures drafted by providers, reviewed by every consumer, frozen (`contracts-v1.0.0`)
- Conventions and decisions: `contracts/README.md`, `contracts/DECISIONS.md`

Phases end on exit criteria, not dates. See `docs/TEAM-SPLIT.md` Section 7.

### Phase 1: Foundation
Parallel Work — Minimal Blocking

Backend (Member A):
- FastAPI project scaffold
- PostgreSQL schema + migrations
- User/auth endpoints
- Learning context endpoints
- Job queue setup

AI Agents (Member B):
- FastAPI scaffold
- Language model client (provider chosen by configuration)
- Agent skeletons (against fixture retriever)

Data + RAG (Member C):
- Neo4j schema + seed data
- ChromaDB setup (NCERT embedding)
- Retrieval layer (fixture first, then real)

Transcription (Member D):
- ASR benchmark (English + Indic engines)
- FastAPI scaffold

Contracts & DevOps (Member A, reviewed by all):
- Docker Compose setup, environment configuration

### Phase 2: Core Workflows
Some Dependencies

Backend:
- Class codes and visibility
- Content generation job endpoints
- Async job queue management
- SSE streaming setup
- Teacher review endpoints

AI Agents / Data+RAG:
- Real retriever swapped in behind the same interface
- Curriculum Agent implementation
- Teaching Agent implementation
- Content Agent implementation
- Review Agent implementation
- Language model error handling

Frontend (against the frozen contract and fixtures):
- Auth UI (login/signup)
- Learning context setup
- Job status display with SSE

### Phase 3: Feature Paths
High Parallelization

Self-Learning Path:
- Topic discovery UI
- Concept explanation display
- Related concepts visualization
- Optional content generation buttons

Teacher-Assisted Path:
- Lecture upload/recording UI
- Transcript view and edit, "Generate materials" form
- Class management UI (create class, join by code)
- Content review panel
- Approve/reject workflow

### Phase 4: Integration & Launch
- End-to-end testing (both paths)
- Multilingual verification
- Error handling robustness
- Security audit
- Performance optimization
- MVP deployment

See [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md) Section 7 for the plan per team member. Where every file goes: [`docs/DIRECTORY-STRUCTURE.md`](docs/DIRECTORY-STRUCTURE.md).

## 6. Deployment Model

### MVP Deployment Target

<p align="center"><img src="docs/diagrams/deployment.svg" alt="One Linux server runs the frontend, the only part published to users, and the backend, content engine, transcription service, speech service and AI service on an internal network. The AI service, the transcription service and the speech service use the graphics card. PostgreSQL, Neo4j and ChromaDB run on the same server, and slide PDFs, lecture audio, the lecture list and the speech model sit on volumes." width="100%"></p>

The frontend is a Next.js server, not a static export. It proxies `/api/*` to the backend, and the studio's requests to the content engine, so the browser sees one origin. Only the frontend is published. The backend (8000), the content engine (8000), the AI service (8001), the transcription service (8002) and the speech service (8003) are reachable only on the internal network. The AI service, the transcription service and the speech service each reserve the graphics card; the speech model leaves it after 120 seconds without a request.

### Why this model

- Simple: a single server, no orchestration complexity.
- Cost-effective: minimal infrastructure for the MVP.
- Scalable after the MVP: it can move to the cloud later.
- Data control: data can stay on premise if needed.

## 7. Team Organization

The 5-person team is split by deployable unit with frozen API contracts, so no member waits
on another. Full details (ownership, contracts layout, interfaces, phase plan) are in
[`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md). The directory layout is in [`docs/DIRECTORY-STRUCTURE.md`](docs/DIRECTORY-STRUCTURE.md).

| Unit | Scope |
|------|-------|
| Backend + Integration | Backend API, PostgreSQL, jobs/SSE, review workflow, `/contracts`, compose |
| AI Agents | Language model client, 4-agent pipeline, prompts |
| Data + RAG | Neo4j curriculum graph, NCERT ingestion, retrieval layer |
| Transcription | ASR engines, diarization, quality flagging |
| Frontend | Next.js app, SSE UI, generated API client |

Key principle: contracts in `/contracts` are ground truth; every consumer develops against the
frozen spec and shared fixtures, with its own test doubles, until the real service lands. There are
no mock servers and no CI checks; conformance is checked in PR review.

## 8. Key Decisions & Rationale

### Monolith vs Microservices

Decision: Three services (Backend, AI, Transcription), not a monolith and not fine-grained microservices

Rationale:
- Monolith would block teams (units need independence)
- Fine-grained microservices are overkill for MVP (too much operational complexity)
- Three services map to three resource profiles and ownership units

### Async vs Sync for Content Generation

Decision: Asynchronous for the user (job + SSE); streamed HTTP between Backend and AI service

Rationale:
- Content generation can take from seconds (one concept) to many minutes (a full lecture)
- A blocking request would freeze the UI (bad UX)
- Frontend gets a `job_id` and follows SSE; Backend holds one streaming connection to the AI service and relays its stage events
- Gives users contextual progress (which stage is running)

### Single-Tenant vs Multi-Tenant

Decision: Single-tenant MVP

Rationale:
- Faster to market
- Simpler schema (no tenant isolation)
- Foundation for multi-tenant (post-MVP)
- Good for initial validation

### Gemini vs other language models

Decision: Gemini, with `gemini-3.5-flash-lite` the default (decision 3.15 in `contracts/DECISIONS.md`). Groq was the first choice and its client code is kept, but it is not tested.

Rationale:
- Every flash model on the tested key has the same limits (1,048,576 input tokens and 65,536 output tokens), so the choice rests on quality and reliability, not context size.
- In a measured comparison of video plans, `gemini-3.6-flash` was reliable and gave the fullest narration; the lighter models were faster but terser.
- Groq's free plan allows 8,000 tokens a minute, which is too small for a full video plan.
- Availability and quota change, and newer models can be overloaded, so the model is a setting, not code.

### Full Version History

Decision: Keep all versions of content and graph changes

Rationale:
- Teachers need audit trail
- Enables rollback if needed
- Supports compliance/accountability
- Standard for education platforms

### Local Filesystem Storage (MVP)

Decision: Local filesystem for lecture audio

Rationale:
- Simple for MVP (no S3/cloud dependencies)
- Sufficient for <100 users
- Post-MVP: Migrate to Cloudflare R2 or S3
- Reduces MVP costs

## Summary of All Decisions

| Decision Area | Choice | Why |
|---|---|---|
| Architecture | Three FastAPI services (Backend, AI, Transcription) | Team parallelization, separation of concerns |
| Data access | One gateway per store (Backend→Postgres, AI service→Neo4j/Chroma) | Single schema owner, no duplicated queries |
| AI call style | Sync HTTP + streamed stage events | Progress without a second job system |
| Contracts | Hand-written OpenAPI + JSON Schema in `/contracts`, frozen at the end of Phase 0 | Ground truth, no blocking |
| Publishing | Teacher-created classes with join codes | Defines which students see which materials |
| Communication | REST API + SSE | Clean APIs, real-time progress streaming |
| Frontend | Next.js + React | Modern, performant, SSR capable |
| Databases | PostgreSQL + Neo4j + ChromaDB | Relational + graph + vector coverage |
| LLM | Gemini, `gemini-3.5-flash-lite` by default (Groq client kept, untested) | Quality and reliability, measured on the project key |
| ASR Models | English: faster-whisper large-v3. Indic: pluggable (IndicConformer / IndicWhisper / AudioX), default chosen by the benchmark | Free, independent engines, teacher toggle |
| Content Generation | Async with SSE | Good UX, non-blocking |
| Job Queue | Postgres `jobs` table + in-process tasks (restart marks running jobs failed, retryable) | MVP simplicity; Redis/worker later with no contract change |
| Multi-tenancy | Single-tenant | Faster MVP, foundation for post-MVP multi-tenancy |
| Data Versioning | Full history | Audit trail, teacher accountability |
| Storage | Local filesystem | MVP simplicity |
| Deployment | Docker Compose on-premise | Simple, cost-effective, scalable |
| Team Size | 5 people, split by unit (see `docs/TEAM-SPLIT.md`) | Parallel work, one owner per unit |

## What's NOT Included (Out of MVP Scope)

- Social learning, leaderboards, gamification
- Institutional administration
- Student progress analytics
- Parent portal
- Cloud deployment (post-MVP)
- Mobile apps (responsive web only)
- Real-time collaboration
- Complex recommendation engines

These are post-MVP features, built after core learning is validated.
