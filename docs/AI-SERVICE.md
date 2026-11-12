<div align="center">

# AI service

Agentic generation, the language model and quality evaluation.

</div>

## Overview

The AI Service orchestrates intelligent content generation through a multi-agent pipeline. 
It handles language model calls (Gemini today), curriculum context retrieval, source material retrieval, 
and quality evaluation—all behind a clean REST API.

## Purpose

Who uses it? Backend API Service (internal)  
What it does? Generate educational content, evaluate quality, retrieve curriculum context  
Why separate? Isolates long-running AI operations from user-facing API  

## Architecture

<p align="center"><img src="diagrams/ai-service.svg" alt="The backend calls the AI service. The AI service queries Neo4j for concepts, retrieves passages from ChromaDB and asks the language model to write." width="100%"></p>

Ownership: Agents/prompts/LLM = Member B; retrieval and curriculum endpoints = Member C. See `docs/TEAM-SPLIT.md`.

Responsibilities
- 4-Agent orchestration (Curriculum → Teaching → Content → Review)
- Language model API integration and caching
- Neo4j graph queries for curriculum context (sole accessor of Neo4j)
- ChromaDB vector retrieval for source material (sole accessor of ChromaDB)
- Streams stage events to the caller
- Content quality evaluation
- Multi-language support
- Error handling and retry logic
- Prompt management and optimization

## Four-Agent Pipeline

### 1. Curriculum Agent
Determines: What curriculum context is relevant?

Calls the retrieval layer (which queries Neo4j) to find:
- Current concept definition
- Prerequisites (what must be known first)
- Related concepts (cross-topic connections)
- Curriculum position (how advanced)
- Cross-subject links (multi-subject concepts)

Output: Structured curriculum context used by next agents

### 2. Teaching Agent
Determines: How should this concept be taught?

Considers:
- Learner's grade/level
- Learning objectives
- Prerequisites just retrieved
- Teaching strategy (explanation, examples, analogies)
- Language and tone for learner
- Complexity level

Output: Teaching strategy and structure for content generation

### 3. Content Agent
Generates: The actual educational material

Uses:
- Curriculum context from Agent #1
- Teaching strategy from Agent #2
- Retrieved source material (via vector retrieval)
- The language model (Gemini) to generate content
- Specified format (explanation, quiz, notes, slides, etc.)

Output: Draft educational material

### 4. Review Agent
Evaluates: Is this content good enough?

Checks:
- Curriculum alignment — Is it correct for learner?
- Factual accuracy — Is it truthful?
- Completeness — Does it cover the topic?
- Age-appropriateness — Suitable for student?
- Clarity — Is it understandable?
- Language quality — Grammar, flow, etc.

Output: Pass/Fail decision + feedback

If Fail → Regenerate with corrections → Evaluate again

## API Summary

### Generation Endpoints (Internal)
```
POST /api/v1/generate/explanation
  → Educational explanation for a concept

POST /api/v1/generate/quiz
  → Quiz questions with answers

POST /api/v1/generate/notes
  → Study notes and summaries

POST /api/v1/generate/slides
  → Slide deck outline

POST /api/v1/generate/answer
  → Grounded answer to a student's question. Request carries the question, grade/subject, optional
    concept_id, `history[]` (last 6 turns, sent by Backend) and optional `allow_ungrounded`.
    If nothing relevant is retrieved the service declines (`grounded: false`) and suggests nearby
    concepts; the student may re-send with `allow_ungrounded: true` for a general-knowledge answer

POST /api/v1/generate/lecture-materials
  → Takes a lecture transcript + context + requested formats; the Curriculum Agent maps the
    transcript to concepts, then materials are generated for each requested format
```

All generation endpoints return a stream of stage events (NDJSON) with a 15 s heartbeat, ending in exactly one `result` or `error` event:
The events come in this order: `curriculum.started`, `curriculum.done`, `teaching.done`, `content.done`, `review.done`, an optional `content.retry`, then `result` or `error`. There is no token streaming; the result arrives whole after review. The service keeps no job table and no database; Backend owns job IDs and persistence. A client disconnect is a cancel: stop calling the language model. Schemas live in `contracts/schemas/`.

Every generate request carries a required `output_language` (en|hi|kn|te|ta) and may carry an optional `revision {previous_body, feedback}` for teacher change requests. Material bodies are typed JSON per format (Markdown only inside text fields). If the Review Agent still fails after the maximum of 5 generations (the first plus 4 retries), the `result` carries `review.passed=false`, scores and `issues[]`. If a lecture matches no curriculum concept, materials are generated from the transcript alone with `grounded: false`. Citations are references only (`source_id, title, chapter, page_range, chunk_id`); passage text never leaves the service.

### Health
```
GET /api/v1/health
```

### Curriculum Endpoints
```
GET /api/v1/curriculum/subjects?grade=
  → Subject slugs available (source of valid `subject` values)

GET /api/v1/curriculum/context/{concept_id}
  → Curriculum context for concept

GET /api/v1/curriculum/search?q=...&grade=&subject=
  → Concept search (Backend proxies for the frontend)

GET /api/v1/curriculum/browse?grade=&subject=
  → Chapters/topics/concepts hierarchy (Backend proxies for the frontend)
```

## Quick Start

### Local Setup
```bash
cd ai-service

# Install dependencies
pip install -r requirements.txt

# Set environment
export NEO4J_URI="bolt://localhost:7687"
export CHROMA_PATH="./chroma_db"
export LLM_PROVIDER="gemini"
export GEMINI_API_KEY="your-api-key"
export GEMINI_MODEL="gemini-3.6-flash"

# Run
uvicorn app.main:app --reload --port 8001
```

### Docker
```bash
docker-compose up ai-service
# Internal only: compose does not publish port 8001 to the host
```

## Language model integration

### Client
The content engine already has a provider-neutral client in `content-engine/app/llm/` that this service can reuse. A provider is chosen by `LLM_PROVIDER` (`gemini`, `groq` or `mock`), and a call asks for schema-constrained JSON that is validated and retried:

```python
from app.llm import build_llm

llm = build_llm(settings)  # provider from LLM_PROVIDER, model from GEMINI_MODEL
draft = await llm.generate_json(system, prompt, QuizDraft)
```

### Limits and cost
- Gemini is the language model for now (decision 3.15 in `contracts/DECISIONS.md`). The recommended model is `gemini-3.6-flash`. Every flash model on the tested key has the same limits: 1,048,576 input tokens and 65,536 output tokens.
- Free-tier quota is per project and not published. A model can answer 503 when it is busy, or 429 when the quota is spent. Cache responses where appropriate and avoid repeated test runs against the same key.
- The backend applies no rate limiting in the MVP, so language model limits reach users as `rate_limited` errors (accepted risk).
- Newer models are not always available. Check the key's model list before changing `GEMINI_MODEL`.

### Error handling
- Language model unavailable (503 or timeout): retry with exponential backoff, then return an error to the backend.
- Quota or rate limit hit: retry with backoff; if still limited, emit an `error` event (`rate_limited`).
- Invalid prompt or malformed response: validate against the schema and retry with the validation error as feedback.

## Neo4j Curriculum Graph

### Query Examples

Get Curriculum Context
```cypher
MATCH (c:Concept {id: $concept_id})
OPTIONAL MATCH (c)-[:PREREQUISITE]->(prereq:Concept)
OPTIONAL MATCH (c)-[:RELATED_TO]-(related:Concept)
OPTIONAL MATCH (c)-[:CROSS_SUBJECT_LINK]-(cross:Concept)
RETURN c, collect(DISTINCT prereq) as prerequisites,
       collect(DISTINCT related) as related_concepts,
       collect(DISTINCT cross) as cross_subject_concepts
```

Find Concepts by Subject
```cypher
MATCH (s:Subject {id: $subject})-[:CONTAINS*]->(c:Concept)
WHERE c.grade <= $grade
RETURN c LIMIT 20
```

## ChromaDB Vector Retrieval

### Embedding Strategy
- Chunk educational documents (NCERT textbooks) into segments
- Embed with a multilingual sentence-transformer model (queries arrive in hi/kn/te/ta; source text is mostly English). Exact model chosen by Data+RAG in Phase 1
- Store in ChromaDB with metadata (source, page, confidence)
- Query: "Find content explaining photosynthesis for Class 7"

### Retrieval Pattern
```python
# Query ChromaDB (lives only inside the retrieval layer, Member C)
results = chroma_client.query(
    query_embeddings=query_embedding,
    n_results=5,
    where={"subject": "science", "grade": 7}
)

# Results include passages and source metadata
```

## Agents Implementation

### Structure
The full layout, with file names and import rules, is in `docs/DIRECTORY-STRUCTURE.md` Section 5.

| Path | What it holds |
|---|---|
| `ai-service/app/` |  |
| `ai-service/app/generate/` | (Member B), /generate/* routers, pipeline, NDJSON streaming |
| `ai-service/app/agents/` | (Member B) |
| `ai-service/app/agents/curriculum_agent.py` |  |
| `ai-service/app/agents/teaching_agent.py` |  |
| `ai-service/app/agents/content_agent.py` |  |
| `ai-service/app/agents/review_agent.py` |  |
| `ai-service/app/prompts/` | (Member B) |
| `ai-service/app/prompts/curriculum.py` |  |
| `ai-service/app/prompts/teaching.py` |  |
| `ai-service/app/prompts/content.py` |  |
| `ai-service/app/prompts/review.py` |  |
| `ai-service/app/llm/` | (Member B), language model client |
| `ai-service/app/retrieval/` | (Member C), Retriever interface, Neo4j + ChromaDB implementations, fixtures |
| `ai-service/app/curriculum/` | (Member C), /curriculum/* endpoints |

### Agent Pattern
```python
class CurriculumAgent:
    def __init__(self, retriever: Retriever):
        self.retriever = retriever   # fixture or real implementation; agents never touch Neo4j directly

    async def execute(self, concept_id: str, context: dict) -> dict:
        """
        Get curriculum context via the retriever
        Return: {concept, prerequisites, related_concepts, ...}
        """
        # Call retriever
        # Process results
        # Return structured context
```

## Prompt Management

### Organized by Agent
- curriculum.py — Prompts for curriculum context retrieval
- teaching.py — Teaching strategy prompts
- content.py — Content generation prompts (notes, quiz, slides, etc.)
- review.py — Evaluation criteria prompts

### Prompt Structure
```python
CURRICULUM_CONTEXT_PROMPT = """
You are an expert curriculum analyst. Given a concept ID,
retrieve and structure the curriculum context including:
- Concept definition
- Prerequisites
- Related concepts
- Learning level
"""
```

## Technology Stack

- Framework: FastAPI
- Language: Python 3.11+
- LLM Client: the Google Gen AI SDK for Gemini (`google-genai`), behind a provider-neutral interface
- Graph Client: Neo4j Python driver
- Vector Store: Chromadb Python client
- Async: Native FastAPI async/await
- Embeddings: Multilingual sentence transformers

## Development Setup

Environment Variables
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=...
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-api-key
GEMINI_MODEL=gemini-3.6-flash
CHROMA_PATH=/app/chroma_db
```

Running Tests
```bash
pytest

# Test specific agent
pytest tests/test_curriculum_agent.py
```

## Deployment

Docker
```dockerfile
FROM python:3.11-slim
# ... build steps ...
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

Environment (docker-compose.yml):
```yaml
ai-service:
  environment:
    NEO4J_URI: bolt://neo4j:7687
    LLM_PROVIDER: gemini
    GEMINI_API_KEY: ${GEMINI_API_KEY}
    GEMINI_MODEL: gemini-3.6-flash
    CHROMA_PATH: /app/chroma_db
```

## For AI Engineers

Phase 1
- [ ] FastAPI scaffold
- [ ] Language model client
- [ ] Agent skeletons against `FixtureRetriever`

Data + RAG (Member C)
- [ ] Neo4j schema + seed graph
- [ ] ChromaDB initialization (NCERT)
- [ ] Retrieval interface + fixture implementation (early Phase 1), real implementation (Phase 2)

Phase 2 
- [ ] Curriculum Agent implementation
- [ ] Teaching Agent implementation
- [ ] Content Agent implementation
- [ ] Review Agent implementation
- [ ] Error handling and retries

Phase 3+
- [ ] Prompt optimization
- [ ] Response caching
- [ ] Performance tuning
- [ ] Multi-language evaluation

## Integration with Backend

Backend calls (the AI service retrieves source material itself, so Backend does not pass any):
```
POST /api/v1/generate/explanation
{
  "concept_id": "ncert-cls7-science-photosynthesis",
  "grade": 7,
  "subject": "science",
  "output_language": "en"
}
```
A teacher change request adds `"revision": {"previous_body": {...}, "feedback": "..."}`. Unknown fields are rejected with 400. Full request schemas: `contracts/openapi/ai-service.yaml`.

AI Service final event (`result`) carries `{"materials": [...]}` (one item for single-format calls, N for `lecture-materials`). Each material has `format`, `output_language`, `grounded`, `concept_ids`, a typed `body`, `citations` and `review {passed, scores, issues, attempts}`. Authoritative schema: `contracts/schemas/generated-content.json`; example: `contracts/fixtures/ai/`.

<div align="center">

## API Reference

Interactive docs: http://localhost:8001/docs (Swagger, when the service is run locally)

System context: See `ARCHITECTURE.md`

</div>
