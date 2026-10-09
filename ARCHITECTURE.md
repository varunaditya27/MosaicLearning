<div align="center">

# MOSAIC LEARNING ARCHITECTURE

**System Design & Technical Decisions**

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

---

## 1. Architectural Overview

### Core Design: Three-Service Architecture

Mosaic uses a **three-service architecture** (Backend API, AI Agent, Transcription) designed for team
parallelization and separation of concerns:

```mermaid
graph TB
    FE["Frontend<br/>Next.js"]
    
    BE["Backend API Service<br/>FastAPI"]
    AI["AI Agent Service<br/>FastAPI"]
    TR["Transcription Service<br/>FastAPI"]
    
    PG["PostgreSQL"]
    NEO["Neo4j"]
    CH["ChromaDB"]
    
    FE -->|REST + SSE| BE
    BE -->|REST| AI
    BE -->|REST| TR
    
    BE -->|Read/Write| PG
    AI -->|Query| NEO
    AI -->|Retrieve| CH
```

Backend never queries Neo4j or ChromaDB directly. Curriculum browse/search goes through the AI service.

### Why Three Services?

| Service | Purpose | Independence |
|---------|---------|---------------|
| **Backend API** | User interactions, content management, orchestration | Handles all user-facing APIs |
| **AI Agent Service** | Agentic generation, Groq API calls, evaluations | Can be slow/resource-intensive without blocking API |
| **Transcription Service** | Speech-to-text, speaker diarization | Can scale independently, flexible ASR models |

This structure enables:
-  **Team Parallelization** — Each unit owner works independently
-  **Fault Isolation** — One service down doesn't block others
-  **Flexible Scaling** — Scale resource-intensive services separately
-  **Technology Flexibility** — Can swap implementations without redesigning

---

## 2. Technology Stack

### Frontend
- **Framework**: Next.js 16 (App Router, created with `create-next-app` defaults; layout in `docs/DIRECTORY-STRUCTURE.md`)
- **Language**: TypeScript
- **UI Library**: React 19
- **Styling**: Tailwind CSS (scaffold default)
- **HTTP Client**: Typed client generated from `/contracts` (OpenAPI)
- **Streaming**: SSE (Server-Sent Events) for real-time progress

### Backend Services
- **Framework**: FastAPI (all three services)
- **Language**: Python 3.11+
- **Database Driver**: SQLAlchemy (PostgreSQL), Backend only
- **Graph Client**: Neo4j Python driver, AI service only
- **Vector Store**: Chromadb Python client, AI service only
- **HTTP Client**: Httpx
- **Server**: Uvicorn

### Data Layer
- **Relational**: PostgreSQL 16 (users, content, sessions, approvals)
- **Graph**: Neo4j 5.26 LTS (curriculum knowledge graph)
- **Vector**: ChromaDB 0.4+ (educational content embeddings)
- **Storage**: Local filesystem (lecture audio). Generated content is typed JSON in PostgreSQL

### AI/LLM
- **LLM API**: Groq Cloud, model `openai/gpt-oss-120b`
- **ASR Models**: faster-whisper large-v3 (English); IndicConformer-600M / IndicWhisper / AudioX-South (Indian languages, default chosen by benchmark)
- **Diarization**: pyannote.audio
- **Embeddings**: Multilingual sentence transformers (for ChromaDB; exact model chosen in Phase 1)

### DevOps
- **Containerization**: Docker
- **Orchestration**: Docker Compose (MVP)
- **Environment**: Python venv
- **Package Manager**: pip

---

## 3. Data Architecture

### PostgreSQL Schema (Relational)

**Core Tables:**
- `users` — Student and teacher accounts (role chosen at signup, unverified)
- `sessions` — Auth sessions with expiry (httpOnly cookies)
- `learning_contexts` — Student's grade, subject, language, curriculum
- `lecture_uploads` — Teacher lecture metadata and audio paths
- `lecture_transcripts` — Original ASR output (segments, confidence) plus the teacher's edited text
- `classes`, `class_members` — Teacher classes and student membership (join by code)
- `generated_content` — AI-generated materials (notes, quizzes, slides, etc.)
- `generated_content_versions` — Full version history
- `jobs` — Generation job state (status, stage, result reference, error); source of truth for `/jobs/*` and SSE resume
- `conversations`, `messages` — Student Q&A history; each conversation is `class` (shared with the class teacher, anonymised) or `private`
- `teacher_reviews` — Teacher approval/rejection workflow
- `approved_materials` — Published materials for students (visible to the class they were published to)

**Key Principle**: Full audit trail and versioning. Teachers can see history of all changes.

See `docs/BACKEND-API.md` (Database Schema). The column-level schema is owned by Member A.

### Neo4j Graph (Curriculum Knowledge)

**Node Types:**
- `Subject` — Science, Math, Languages, etc.
- `Chapter` — Major sections of curriculum
- `Topic` — Specific topics within chapters
- `Concept` — Individual concepts (Photosynthesis, Fractions, etc.)

**Relationship Types:**
- `CONTAINS` — Structural hierarchy
- `PREREQUISITE` — Required prerequisite knowledge
- `RELATED_TO` — Concepts related across topics
- `CROSS_SUBJECT_LINK` — Connections between subjects

**Key Principle**: Graph is foundational. Every AI interaction starts with graph queries 
to determine: "What is relevant and appropriate for this learner?"

See `docs/AI-SERVICE.md` (Neo4j Curriculum Graph) for query examples.

### ChromaDB (Vector Embeddings)

**Collections:**
- `ncert_textbooks` — Educational source material (vectorized)
- `teacher_materials` — Approved teacher resources (future)
- `lecture_transcripts` — Transcribed lectures (future)

**Embedding Strategy**: 
- Chunk documents into semantically meaningful segments
- Embed with a **multilingual** sentence-transformer model (students query in Hindi/Kannada/Telugu/Tamil against mostly English textbook text; model chosen by Data+RAG in Phase 1)
- Index with ChromaDB for semantic retrieval
- Store metadata (source, page, confidence) with vectors

**Key Principle**: Vectors ground AI output in actual educational content. No fabrication.

---

## 4. Service Architecture

### Backend API Service (FastAPI)

**Responsibilities:**
- User authentication & session management (JWT in httpOnly cookies)
- Learning context management
- Content storage, versioning and reads
- Job orchestration (queuing generation tasks)
- Transcription job submission
- Curriculum queries (proxied to the AI service; no direct Neo4j access)
- Class management (class codes) and teacher review workflow
- Content approval and publishing
- SSE stream setup for progress updates

**API Structure:**
```
/api/v1/
├── /auth/ ..................... Register, login, logout, refresh
├── /users/me .................. Current user, account deletion
├── /context/ .................. Learning context setup
├── /classes/ .................. Class creation + join by code
├── /content/ .................. Content management
├── /generate/ ................. Submit generation jobs (explanation, quiz, notes, slides)
├── /jobs/ ..................... Job status/results/stream, cancel
├── /conversations/ ............ Student Q&A chats and history
├── /lectures/ ................. Lecture upload, transcript, materials generation
├── /curriculum/ ............... Subjects, browse, search, concept context (proxied to AI service)
└── /teacher/ .................. Teacher review workflow
```

See `docs/BACKEND-API.md` for complete API reference.

### AI Agent Service (FastAPI)

**Responsibilities:**
- Groq LLM API integration
- Agentic generation pipeline:
  1. **Curriculum Agent** — Extract relevant concepts
  2. **Teaching Agent** — Determine teaching strategy
  3. **Content Agent** — Generate educational material
  4. **Review Agent** — Evaluate quality
- Prompt management for all agents
- Neo4j graph queries and ChromaDB retrieval (sole accessor of both)
- Streams stage-progress events to the Backend
- Response caching (where applicable)

**API Structure:**
```
/api/v1/ (Internal - Backend only)
├── /generate/explanation ... Generate concept explanation
├── /generate/quiz .......... Generate quiz questions
├── /generate/notes ........ Generate study notes
├── /generate/slides ........ Generate slide outline
├── /generate/answer ........ Answer a student question (grounded)
├── /generate/lecture-materials Materials from a lecture transcript
├── /curriculum/subjects .... Subjects in the graph
├── /curriculum/context ..... Get curriculum context
├── /curriculum/search ...... Topic search (proxied by Backend)
└── /curriculum/browse ...... Browse by subject/chapter (proxied by Backend)
```

See `docs/AI-SERVICE.md` for complete details.

### Transcription Service (FastAPI)

**Responsibilities:**
- Reads audio from the shared volume (written by Backend)
- ASR model selection (`english` or `indic`, chosen by teacher toggle)
- Speech-to-text conversion
- Speaker diarization (separate speakers)
- Confidence score generation
- Metadata extraction (duration, detected languages, etc.)
- Error handling and quality flagging
- Reads audio from the shared volume; returns results over HTTP (no database access)

**API Structure:**
```
/api/v1/ (Internal - Backend only)
├── POST /transcribe ........... Submit transcription job
├── GET /transcribe/{job_id} ... Check job status
├── GET /transcribe/{job_id}/result ... Get transcript
└── DELETE /transcribe/{job_id} ... Cancel / discard
```

See `docs/TRANSCRIPTION-SERVICE.md` for complete details.

---

## 5. Development Sequence

### Phase 0: Contract
**Gate for everything else**

- `/contracts` OpenAPI + schemas + fixtures drafted by providers, reviewed by every consumer, frozen (`contracts-v1.0.0`)
- Conventions and decisions: `contracts/README.md`, `contracts/DECISIONS.md`

Phases end on exit criteria, not dates. See `docs/TEAM-SPLIT.md` Section 7.

### Phase 1: Foundation
**Parallel Work — Minimal Blocking**

**Backend (Member A):**
- FastAPI project scaffold
- PostgreSQL schema + migrations
- User/auth endpoints
- Learning context endpoints
- Job queue setup

**AI Agents (Member B):**
- FastAPI scaffold
- Groq client wrapper
- Agent skeletons (against fixture retriever)

**Data + RAG (Member C):**
- Neo4j schema + seed data
- ChromaDB setup (NCERT embedding)
- Retrieval layer (fixture first, then real)

**Transcription (Member D):**
- ASR benchmark (English + Indic engines)
- FastAPI scaffold

**Contracts & DevOps (Member A, reviewed by all):**
- Docker Compose setup, environment configuration

### Phase 2: Core Workflows
**Some Dependencies**

**Backend:**
- Class codes and visibility
- Content generation job endpoints
- Async job queue management
- SSE streaming setup
- Teacher review endpoints

**AI Agents / Data+RAG:**
- Real retriever swapped in behind the same interface
- Curriculum Agent implementation
- Teaching Agent implementation
- Content Agent implementation
- Review Agent implementation
- Groq error handling

**Frontend (against the frozen contract and fixtures):**
- Auth UI (login/signup)
- Learning context setup
- Job status display with SSE

### Phase 3: Feature Paths
**High Parallelization**

**Self-Learning Path:**
- Topic discovery UI
- Concept explanation display
- Related concepts visualization
- Optional content generation buttons

**Teacher-Assisted Path:**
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

---

## 6. Deployment Model

### MVP Deployment Target

**Simple On-Premise/Local Server:**

```
┌─────────────────────────────────────────────────────┐
│           Linux Server (local/on-premise)           │
│     IP: 192.168.x.x or public IP                    │
│                                                     │
│  ┌───────────────────────────────────────────────┐  │
│  │ Docker (3 containers)                         │  │
│  │ ├── Backend API (port 8000)                   │  │
│  │ ├── AI Service (port 8001)                    │  │
│  │ └── Transcription Service (port 8002)         │  │
│  └───────────────────────────────────────────────┘  │
│                                                     │
│  ┌───────────────────────────────────────────────┐  │
│  │ Databases (on same server)                    │  │
│  │ ├── PostgreSQL (port 5432)                    │  │
│  │ ├── Neo4j (port 7687)                         │  │
│  │ └── ChromaDB (embedded)                       │  │
│  └───────────────────────────────────────────────┘  │
│                                                     │
│  ┌───────────────────────────────────────────────┐  │
│  │ Storage                                       │  │
│  │ └── /storage/lectures                         │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘

Frontend: Next.js server (not a static export): it proxies /api/* to the Backend so the browser
          sees one origin. Only Backend (8000) and the frontend are published; AI (8001) and
          Transcription (8002) are reachable only on the internal network
Users access: http://mosaic.local or public domain
```

### Why This Model?

-  **Simple**: Single server, no orchestration complexity
-  **Cost-effective**: Minimal infrastructure for MVP
-  **Scalable post-MVP**: Can migrate to cloud later
-  **Data control**: On-premise data residency if needed

---

## 7. Team Organization

The 5-person team is split by **deployable unit** with frozen API contracts, so no member waits
on another. Full details (ownership, contracts layout, interfaces, phase plan) are in
[`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md). The directory layout is in [`docs/DIRECTORY-STRUCTURE.md`](docs/DIRECTORY-STRUCTURE.md).

| Unit | Scope |
|------|-------|
| Backend + Integration | Backend API, PostgreSQL, jobs/SSE, review workflow, `/contracts`, compose |
| AI Agents | Groq wrapper, 4-agent pipeline, prompts |
| Data + RAG | Neo4j curriculum graph, NCERT ingestion, retrieval layer |
| Transcription | ASR engines, diarization, quality flagging |
| Frontend | Next.js app, SSE UI, generated API client |

**Key principle:** contracts in `/contracts` are ground truth; every consumer develops against the
frozen spec and shared fixtures, with its own test doubles, until the real service lands. There are
no mock servers and no CI checks; conformance is checked in PR review.

---

## 8. Key Decisions & Rationale

### Monolith vs Microservices

**Decision**: Three services (Backend, AI, Transcription), not a monolith and not fine-grained microservices

**Rationale**:
- Monolith would block teams (units need independence)
- Fine-grained microservices are overkill for MVP (too much operational complexity)
- Three services map to three resource profiles and ownership units

### Async vs Sync for Content Generation

**Decision**: Asynchronous for the user (job + SSE); streamed HTTP between Backend and AI service

**Rationale**:
- Content generation can take from seconds (one concept) to many minutes (a full lecture)
- A blocking request would freeze the UI (bad UX)
- Frontend gets a `job_id` and follows SSE; Backend holds one streaming connection to the AI service and relays its stage events
- Gives users contextual progress (which stage is running)

### Single-Tenant vs Multi-Tenant

**Decision**: Single-tenant MVP

**Rationale**:
- Faster to market
- Simpler schema (no tenant isolation)
- Foundation for multi-tenant (post-MVP)
- Good for initial validation

### Groq (Free Tier) vs Other LLMs

**Decision**: Groq Cloud API with `openai/gpt-oss-120b`

**Rationale**:
- Free tier suitable for MVP
- Good quality output
- Live with rate limits (acceptable for pilot)
- Can upgrade tier without code changes

### Full Version History

**Decision**: Keep all versions of content and graph changes

**Rationale**:
- Teachers need audit trail
- Enables rollback if needed
- Supports compliance/accountability
- Standard for education platforms

### Local Filesystem Storage (MVP)

**Decision**: Local filesystem for lecture audio

**Rationale**:
- Simple for MVP (no S3/cloud dependencies)
- Sufficient for <100 users
- Post-MVP: Migrate to Cloudflare R2 or S3
- Reduces MVP costs

---

## Summary of All Decisions

| Decision Area | Choice | Why |
|---|---|---|
| **Architecture** | Three FastAPI services (Backend, AI, Transcription) | Team parallelization, separation of concerns |
| **Data access** | One gateway per store (Backend→Postgres, AI service→Neo4j/Chroma) | Single schema owner, no duplicated queries |
| **AI call style** | Sync HTTP + streamed stage events | Progress without a second job system |
| **Contracts** | Hand-written OpenAPI + JSON Schema in `/contracts`, frozen at the end of Phase 0 | Ground truth, no blocking |
| **Publishing** | Teacher-created classes with join codes | Defines which students see which materials |
| **Communication** | REST API + SSE | Clean APIs, real-time progress streaming |
| **Frontend** | Next.js + React | Modern, performant, SSR capable |
| **Databases** | PostgreSQL + Neo4j + ChromaDB | Relational + graph + vector coverage |
| **LLM** | Groq Cloud `openai/gpt-oss-120b` (free tier) | Quality output, no costs |
| **ASR Models** | English: faster-whisper large-v3. Indic: pluggable (IndicConformer / IndicWhisper / AudioX), default chosen by the benchmark | Free, independent engines, teacher toggle |
| **Content Generation** | Async with SSE | Good UX, non-blocking |
| **Job Queue** | Postgres `jobs` table + in-process tasks (restart marks running jobs failed, retryable) | MVP simplicity; Redis/worker later with no contract change |
| **Multi-tenancy** | Single-tenant | Faster MVP, foundation for post-MVP multi-tenancy |
| **Data Versioning** | Full history | Audit trail, teacher accountability |
| **Storage** | Local filesystem | MVP simplicity |
| **Deployment** | Docker Compose on-premise | Simple, cost-effective, scalable |
| **Team Size** | 5 people, split by unit (see `docs/TEAM-SPLIT.md`) | Parallel work, one owner per unit |

---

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

---

## Next Steps

1. **Read specific service docs** in `/docs/` based on your role
2. **Review workflows** in `/docs/TEACHER-ASSISTED-WORKFLOW.md` and `/docs/SELF-LEARNING-WORKFLOW.md`
3. **Start Phase 1 tasks** from Development Sequence above
4. **Reference this doc** when architectural questions arise

---

<div align="center">

## 📚 Service Documentation

**BACKEND-API.md** • **AI-SERVICE.md** • **TRANSCRIPTION-SERVICE.md**

**Workflow Documentation**

**TEACHER-ASSISTED-WORKFLOW.md** • **SELF-LEARNING-WORKFLOW.md**

</div>
