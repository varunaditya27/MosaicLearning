<div align="center">

# 🎓 MOSAIC LEARNING

**See how it all fits together.**

*A curriculum-grounded learning platform connecting knowledge, language, and classroom context*

</div>

---

## Overview

**Mosaic Learning** is a curriculum-grounded learning platform that turns fragmented learning into meaningful understanding.

The platform serves two complementary learning paths:

### 📚 Multilingual Self-Learning
✅ Students explore concepts in their preferred regional language  
✅ Grounded in curriculum context  
✅ AI-powered explanations with prerequisite discovery  
✅ Optional learning format generation (quizzes, notes, slides)

### 👨‍🏫 Teacher-Assisted Learning  
✅ Teachers capture classroom lectures  
✅ Automatically transformed into structured learning materials  
✅ Students continue learning after class  
✅ Teacher maintains control over published materials

### 🔗 Shared Foundation
✅ **Curriculum Knowledge Graph** — Neo4j concept relationships  
✅ **Dual RAG Architecture** — Graph context + source material  
✅ **Agentic Generation** — Multi-agent quality pipeline  
✅ **Human-in-the-Loop** — Nothing reaches a class without teacher approval  
✅ **Multilingual** — Content in Indian regional languages  

---

## 🚀 Quick Start

### Docker Compose (Recommended)

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Add your Groq API key (and a Hugging Face token for pyannote)
# GROQ_API_KEY=your-key-here
# HF_TOKEN=your-token-here

# 3. Start all services
docker-compose up -d

# 4. Access the platform
# Frontend:        http://localhost:3000
# Backend API:     http://localhost:8000/docs
```

> The AI service (8001) and Transcription service (8002) are internal: compose does not publish them to
> the host. To work on one of them, run it locally with `uvicorn` and open its `/docs` on that port.

> `.env.example` and `docker-compose.yml` do not exist yet. They are created in Phase 0 by the
> Backend + Integration owner (see [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md)).

---

## 📚 Documentation Guide

| Document | Purpose | Read When |
|----------|---------|-----------|
| **ARCHITECTURE.md** | 🏗️ Complete system design & decisions | First thing |
| **docs/BACKEND-API.md** | ⚙️ Backend service details | Before backend dev |
| **docs/AI-SERVICE.md** | 🧠 AI agent service details | Before AI dev |
| **docs/TRANSCRIPTION-SERVICE.md** | 🎙️ Speech-to-text service | Before audio work |
| **docs/TEACHER-ASSISTED-WORKFLOW.md** | 👨‍🏫 Lecture → published materials | To understand flow |
| **docs/SELF-LEARNING-WORKFLOW.md** | 📖 Student exploration → learning | To understand flow |
| **docs/TEAM-SPLIT.md** | 👥 Ownership, contracts, phase plan | Before writing any code |
| **docs/DIRECTORY-STRUCTURE.md** | 🗂️ Where every file goes, per unit | Before creating files |
| **AGENTS.md** | 🤖 Rules for every contributor and every AI coding agent | Before your first change |
| **contracts/README.md**, **contracts/DECISIONS.md** | 📜 API contracts, conventions, every decision and why | Before touching anything across units |

---

## 🏗️ System Architecture

```
Frontend (Next.js)
    ↓ HTTP + SSE
┌───────────────────────────────┐
│ Backend API (FastAPI)         │
│ • User auth                   │
│ • Content management          │
│ • Job orchestration           │
└─────┬──────────────┬──────────┘
      │              │
   HTTP          HTTP
      │              │
┌─────▼───┐  ┌──────▼──────────┐
│ AI      │  │ Transcription   │
│ Service │  │ Service         │
│(FastAPI)│  │ (FastAPI)       │
└─────┬───┘  └─────────────────┘
      │
  Neo4j + ChromaDB          Backend ──► PostgreSQL
```

---

## 💻 Technology Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Next.js 16 + React 19 + TypeScript + Tailwind CSS |
| **Backend** | FastAPI + Python 3.11+ |
| **AI Service** | FastAPI + Python 3.11+ |
| **Transcription** | FastAPI + faster-whisper (English) + IndicConformer/IndicWhisper (Indian languages) + pyannote |
| **Databases** | PostgreSQL + Neo4j + ChromaDB |
| **LLM** | Groq Cloud (`openai/gpt-oss-120b`) |
| **Storage** | Local Filesystem |
| **Deployment** | Docker + Docker Compose |
| **Package Manager** | pip |

---

## 🎯 MVP Features

### For Students ✅
- ✅ Choose learning context (grade, subject, language)
- ✅ Explore topics and discover prerequisites
- ✅ Get AI explanations grounded in curriculum
- ✅ See connections between concepts
- ✅ Ask curriculum-aligned questions
- ✅ Generate learning formats (quizzes, notes, slides)

### For Teachers ✅
- ✅ Record or upload classroom lectures
- ✅ Auto-transcription (English or Indian languages, chosen with a toggle)
- ✅ Auto-generated learning materials
- ✅ Review and approve content
- ✅ Provide feedback for regeneration
- ✅ Publish materials to students

### Shared Intelligence ✅
- ✅ Curriculum knowledge graph
- ✅ Graph-based retrieval (conceptual context)
- ✅ Vector-based retrieval (source material)
- ✅ 4-agent orchestration pipeline
- ✅ Quality evaluation & validation
- ✅ Content versioning & history

---

## 👥 Team Structure

**5-person team, one owner per deployable unit.**

| Unit | Focus |
|------|-------|
| 🔧 Backend + Integration | API, PostgreSQL, jobs/SSE, review workflow, contracts, compose |
| 🧠 AI Agents | Groq integration, 4-agent pipeline, prompts |
| 🕸️ Data + RAG | Neo4j curriculum graph, NCERT ingestion, retrieval layer |
| 🎙️ Transcription | ASR engines (English + Indic), diarization, quality flags |
| 🎨 Frontend | Next.js UI, SSE progress, teacher/student flows |

**Design Principle:** contracts in `/contracts` are ground truth and every consumer works against the
frozen spec and shared fixtures, so no unit blocks another. Work moves in phases, not dates. See [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md).

---

## 📖 Getting Started by Role

### 🔧 Backend + Integration
1. Read [`AGENTS.md`](AGENTS.md) and [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md)
2. Read [`docs/BACKEND-API.md`](docs/BACKEND-API.md) and [`contracts/README.md`](contracts/README.md)
3. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) Section 3
4. Review the Quick Start above

### 🧠 AI Agents / 🕸️ Data + RAG
1. Read [`AGENTS.md`](AGENTS.md), [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md) and [`docs/AI-SERVICE.md`](docs/AI-SERVICE.md)
2. Read `contracts/openapi/ai-service.yaml` and `contracts/retrieval-interface.md`
3. Study workflows in `docs/`

### 🎙️ Transcription
1. Read [`AGENTS.md`](AGENTS.md), [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md) Section 6 and [`docs/TRANSCRIPTION-SERVICE.md`](docs/TRANSCRIPTION-SERVICE.md)
2. Read `contracts/openapi/transcription.yaml`

### 🎨 Frontend
1. Read [`AGENTS.md`](AGENTS.md) and [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md)
2. Study both workflow docs
3. Develop against the frozen `/contracts` spec and `contracts/fixtures/`

### 🔐 DevOps / Infrastructure
Owned by the Backend + Integration member.
1. Read `ARCHITECTURE.md` Section 6
2. Review `docker-compose.yml` (once created in Phase 0)
3. Check the Quick Start above

---

## 🔗 Key Reference

| What | Where |
|------|-------|
| 🏗️ System design | `ARCHITECTURE.md` |
| ⚙️ Backend API | `docs/BACKEND-API.md` |
| 🧠 AI agents | `docs/AI-SERVICE.md` |
| 🎙️ Transcription | `docs/TRANSCRIPTION-SERVICE.md` |
| 👨‍🏫 Teacher workflow | `docs/TEACHER-ASSISTED-WORKFLOW.md` |
| 📖 Student workflow | `docs/SELF-LEARNING-WORKFLOW.md` |
| 👥 Team split & contracts | `docs/TEAM-SPLIT.md`, `contracts/` (specs, schemas, fixtures, `DECISIONS.md`) |
| 🤖 Working rules | `AGENTS.md` |

---

## ❓ FAQ

**Q: Why two learning paths?**  
A: Self-learning is student-driven (explore). Teacher-assisted is teacher-driven (lecture → materials). Both use same intelligence layer.

**Q: Monolith or microservices?**  
A: Three services (Backend, AI, Transcription): not a monolith, not fine-grained microservices.

**Q: What LLM?**  
A: Groq Cloud API, model `openai/gpt-oss-120b`. Free tier for the MVP.

**Q: How to run locally?**  
A: Docker Compose recommended. See Quick Start above.

**Q: Who decides architecture?**  
A: Architecture is in `ARCHITECTURE.md`; every API decision and its reason is in `contracts/DECISIONS.md`. Cross-unit changes need the group (see `AGENTS.md`).

---

<div align="center">

## 🚀 Ready to Build?

Start with **ARCHITECTURE.md** for the complete picture.

Then pick your service doc based on your role.

Questions? Everything is documented.

</div>
