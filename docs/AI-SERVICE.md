<div align="center">

# AI service

Curriculum search and grounded answers to students' questions. Internal to the compose network.

</div>

## What it does today

- `/curriculum/*`: the science curriculum for classes 6 to 10 as a graph (subject, chapter, topic, concept, and which
  concept a student must learn first), and search over it in English, Hindi, Kannada, Telugu and Tamil.
- `/generate/answer`: Mira's answers to students. The answer is written from textbook passages and checked before it
  is returned. When the textbook does not cover the question, the service declines instead of guessing.
- The other `/generate/*` endpoints (explanation, notes, quiz, slides, lecture materials) are not built here. The content
  engine makes those materials (`contracts/DECISIONS.md` P20, P21, P28).

<p align="center"><img src="diagrams/ai-service.svg" alt="The backend calls the AI service. The AI service queries Neo4j for concepts, retrieves passages from ChromaDB and asks the language model to write." width="100%"></p>

Ownership: agents, prompts and the language model client are Member B's; retrieval, the curriculum endpoints and
`data/` are Member C's (`docs/TEAM-SPLIT.md`).

## How a question is answered

Asha, in class 7, asks in Kannada: "ಸಸ್ಯಗಳು ತಮ್ಮ ಆಹಾರವನ್ನು ಹೇಗೆ ತಯಾರಿಸುತ್ತವೆ?" (How do plants make their food?)

1. The backend sends the question, her grade, the last 6 messages and the answer language to `/generate/answer`.
2. The retriever reads the script, sees Kannada, and translates the question to English on the GPU with IndicTrans2.
   This is local; nothing leaves the machine.
3. The English question is turned into a vector by Qwen3-Embedding-0.6B and compared with the 415 concept
   descriptions and the 1,925 textbook passages in ChromaDB.
4. Matches below the relevance threshold are dropped. If no passage is left, Mira declines and suggests nearby
   concepts; no language model call is made.
5. Otherwise Gemini writes the answer in Kannada from the passages only, and a second Gemini call scores it on six
   criteria. A low score sends the reviewer's issues back for another try, at most 5 tries in all.
6. The result carries the answer and citations (chapter and pages), never the passage text.

Measured end to end on the demo stack: about 4 seconds for a grounded answer, and under a second for a decline.

## Retrieval

| Part | Choice | Why |
|---|---|---|
| Embedding model | `Qwen/Qwen3-Embedding-0.6B` (Apache 2.0), local, on the GPU | Local and free; strongest on English retrieval in the comparison below |
| Query translation | `ai4bharat/indictrans2-indic-en-dist-200M` (MIT), local, pinned revision | Embedding Indian-language questions directly missed the right chapter too often |
| Vector store | ChromaDB 1.5.9, collections `passages` and `concepts`, cosine distance | Fixed stack (AGENTS.md 3.4) |
| Graph | Neo4j 5.26, built from `data/graph/seeds/ncert-science.json` | Fixed stack |

The translation model is gated on Hugging Face: `HF_TOKEN` must belong to an account that accepted its terms, and it is
read from the root `.env`. The model's own code is loaded with `trust_remote_code`; the pinned revision fixes which
code runs. It needs transformers 4 (`requirements.txt` says why).

### Measured results

20 hand-written questions, each in English, Hindi, Kannada, Telugu and Tamil (translations by the developer, not
checked by a native speaker), plus 8 off-topic questions. "Found" means the chapter that answers it is in the top 5.
Run it again with `docker compose run --rm ai-service python /data/eval/run_eval.py`.

| Approach | en | hi | kn | te | ta | Off-topic kept out? |
|---|---|---|---|---|---|---|
| Qwen3-0.6B alone | 100% | 95% | 65% | 70% | 60% | No |
| bge-m3 alone | 100% | 95% | 100% | 90% | 90% | No |
| multilingual-e5-large-instruct alone | 100% | 95% | 90% | 100% | 95% | No |
| IndicTrans2 200M, then Qwen3-0.6B (chosen) | 100% | 100% | 100% | 95% | 95% | Yes |

"Kept out" means a single threshold separates them: with translation, 90% of real questions score above 0.678 on
passages and no off-topic one above 0.531. The thresholds are 0.60 for passages and 0.55 for concepts (concepts: real
questions above 0.609 at the 10th percentile, off-topic at most 0.498). The cost: the lowest-scoring real questions
(about 0.44) are declined rather than answered. Twenty questions is a small set; one question is 5 points.

### The curriculum graph

The graph was written by hand from each chapter's sections, keywords and end-of-chapter summary, in
`data/graph/seeds/grade6.py` to `grade10.py`: 63 chapters, 139 topics, 415 concepts and 485 "learn this first" links.
`data/ingestion/build_seed.py` turns those files into `ncert-science.json` and refuses an unknown prerequisite, a
duplicate concept, a prerequisite taught in a later chapter, or a loop. Concept ids are slugs such as
`ncert-cls7-science-photosynthesis`; they are made only there, so reloading never changes them. "Related" links are
added at load time between concepts whose descriptions are very close in meaning (similarity 0.75 or more): 23 links.
There is one subject, so no cross-subject links exist.

### Loading

Offline, from the textbooks in `data/raw/` (not in git):

```bash
python3 data/ingestion/build_seed.py                              # after editing a gradeN.py file
docker compose run --rm ai-service python /data/ingestion/load.py # replaces what is in Neo4j and ChromaDB
```

`load.py` reads each PDF page, drops the printer's lines ("Reprint 2026-27", running headers), keeps the page number
printed in the book, and splits each chapter into chunks of about 200 words that end on a sentence, with one sentence of
overlap. A citation's `page_range` is the printed page numbers.

### Retriever

`app/retrieval/neo4j_chroma.py` implements `contracts/retrieval-interface.md` exactly. Two extra methods, `subjects` and
`browse`, serve `/curriculum/*`. `passages(..., concept_ids)` restricts the search to the chapters those concepts are in.
`FixtureRetriever` serves invented one-chapter data for tests and for running without the stores (`RETRIEVER=fixture`).

## Running it

Settings come from `ai-service/.env` (see `ai-service/.env.example`): `GEMINI_API_KEY`, `GEMINI_MODEL`
(`gemini-3.5-flash-lite`, whose free tier allows 15 requests a minute), and `RETRIEVER`. `NEO4J_PASSWORD` and `HF_TOKEN`
come from the root `.env` because other services share them. The service needs an NVIDIA GPU in Docker (it falls back to
the CPU without one, slowly). It loads about 1.6 GB of models on start.

```bash
docker compose up -d neo4j chroma ai-service
docker compose run --rm --no-deps -e RETRIEVER=fixture ai-service python -m pytest -q   # 20 tests, no stores needed
docker compose run --rm -e LIVE=1 ai-service python -m pytest -q tests/retrieval/test_live.py
```

## The answer stream

Every `/generate/*` call returns NDJSON stage events, a `heartbeat` after 15 s of silence, and exactly one `result` or
`error` (`contracts/schemas/stage-event.json`). A client disconnect cancels the work. For an answer the events are
`curriculum.started`, `curriculum.done`, `content.started`, `content.done`, `review.started`, `review.done`, with
`content.retry` before each retry, then `result`. A decline skips the writing and review events. A declined answer has
nothing to review, so its `review` block reports a pass with full scores and one attempt.

Questions, history and passages are fenced in the prompts and named as data, so text inside them cannot change the
instructions.

## Planned: the four-agent pipeline

Member B's design for the other `/generate/*` endpoints, not built yet: a Curriculum Agent (finds the concept's context
through the retriever), a Teaching Agent (chooses how to teach it), a Content Agent (writes the material) and a Review
Agent (scores it on the same six criteria and sends it back, at most 5 generations). Agents receive a `Retriever` by
constructor injection and never import `neo4j` or `chromadb`.

