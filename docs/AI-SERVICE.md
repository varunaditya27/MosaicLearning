<div align="center">

# AI service

Curriculum search, grounded answers to students' questions, and study material about one concept. Internal to the compose network.

</div>

## What it does today

- `/curriculum/*`: the science curriculum for classes 6 to 10 as a graph (subject, chapter, topic, concept, and which
  concept a student must learn first), and search over it in English, Hindi, Kannada, Telugu and Tamil.
- `/generate/answer`: Mira's answers to students. The answer is written from textbook passages and checked before it
  is returned. When the textbook does not cover the question, a school science or mathematics question gets a short
  general answer that says it is not from the textbook; any other question is declined (`allow_ungrounded`, which the
  backend turns on by default).
- `/generate/explanation`, `/generate/notes`, `/generate/quiz` and `/generate/slides`: study material about one concept,
  written from its place in the graph and its textbook passages, checked, and rewritten from the review's issues at most
  5 times. A `revision {previous_body, feedback}` makes a new version from a teacher's feedback.
- `/generate/lecture-materials`: notes, an explanation, a quiz or slides from a lecture transcript. The transcript is read
  in pieces, each piece is matched to textbook concepts, and the concepts the lecture returns to most ground each
  material, which is then written and checked like material about one concept (`app/agents/lecture_agent.py`). The
  content engine's studio makes its own materials without the textbook (`contracts/DECISIONS.md` P20, P21, P28, P29).

<p align="center"><img src="diagrams/ai-service.svg" alt="The backend calls the AI service. The AI service translates and embeds questions on the graphics card, queries Neo4j for concepts, retrieves textbook passages from ChromaDB and asks Gemini 3.5 Flash Lite to write and check." width="100%"></p>

Ownership: agents, prompts and the language model client are Member B's; retrieval, the curriculum endpoints and
`data/` are Member C's (`docs/TEAM-SPLIT.md`).

## How a question is answered

Asha, in class 7, asks in Kannada: "ಸಸ್ಯಗಳು ತಮ್ಮ ಆಹಾರವನ್ನು ಹೇಗೆ ತಯಾರಿಸುತ್ತವೆ?" (How do plants make their food?)

1. The backend sends the question, her grade, the last 6 messages and the answer language to `/generate/answer`.
2. The retriever reads the script, sees Kannada, and translates the question to English on the GPU with IndicTrans2.
   This is local; nothing leaves the machine.
3. The English question is turned into a vector by Qwen3-Embedding-0.6B and compared with the 415 concept
   descriptions and the 1,925 textbook passages in ChromaDB.
4. Matches below the relevance threshold are dropped (see "How relevant is relevant" below). If no passage is left, or
   the passages found turn out not to answer the question, Gemini rewrites the question once as a standalone English
   question, using the last messages ("why is it important?" becomes "Why is photosynthesis important?", and an Indian
   language typed in English letters or a spelling slip is fixed), and the search runs again. A rewrite that fails or
   takes over 10 s is skipped. If there is still no passage, a school science or mathematics question is answered in a few sentences from general
   knowledge, with a line saying it is not from the textbook; anything else, or any question when `allow_ungrounded` is
   off, is declined with nearby concepts suggested.
5. Otherwise Gemini writes the answer in Kannada from the passages only, and a second Gemini call scores it on six
   criteria. A low score sends the reviewer's issues back for another try, at most 5 tries in all.
6. The result carries the answer and citations (chapter and pages), never the passage text. A citation is only a passage
   the model named and the search returned; an answer that names none has no citation and is marked not grounded.

Measured end to end on the demo stack: about 4 seconds for a grounded answer. A decline now includes the rewrite call, about a second more (the Gemini calls in the service log are about 0.9 s apart).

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
passages and no off-topic one above 0.531. Twenty questions is a small set; one question is 5 points.

#### How relevant is relevant

A single passage line of 0.60 declined too many plain questions. Measured on 930 on-topic questions ("What is X?" and
"Explain X." for each of the 415 concepts, plus the 20 above in five languages) and 56 off-topic ones (trivia, other
subjects, science beyond the syllabus, chit-chat, junk; English only, written for this test), the single line kept
92.4% and let 0 of 56 through. "What are proteins?" scored 0.551. Between about 0.50 and 0.60 the two kinds overlap, so
a second signal decides:

- A passage scoring 0.60 or more counts on its own.
- One scoring 0.50 to 0.60 counts when the best matching concept scores 0.52 or more, or when the caller already knows
  the topic by passing `concept_ids` (lecture and material generation, which search inside one concept's chapter).
- Below 0.50 never counts. Concepts still need 0.55.

On the same questions this keeps 99.1% and lets 1 of 56 through ("repeat after me: plants are made of cheese", which does
mention plants; the answer step still has to find an answer in the passages). All 415 concepts now find a passage in
their own chapter; 5 did not before. The values are `passage_threshold`, `passage_floor` and `concept_confirms` in
`app/config.py`.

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

The service keeps answering during a load, and a failed load leaves the old data in place. The new ChromaDB collections
are built under temporary names, the graph is replaced in one transaction, the counts are checked, and only then are the
collections swapped in. On the demo data a load takes about 90 seconds, and a reload gives the same ids, text, metadata and
vectors.

`load.py` reads each PDF page, drops the printer's lines ("Reprint 2026-27", running headers), keeps the page number
printed in the book, and splits each chapter into chunks of about 200 words that end on a sentence, with one sentence of
overlap. A citation's `page_range` is the printed page numbers.

### Retriever

`app/retrieval/neo4j_chroma.py` implements `contracts/retrieval-interface.md` exactly. Two extra methods, `subjects` and
`browse`, serve `/curriculum/*`. `passages(..., concept_ids)` restricts the search to the chapters those concepts are in.
`FixtureRetriever` serves invented one-chapter data for tests and for running without the stores (`RETRIEVER=fixture`).

When Neo4j or ChromaDB cannot be reached, a request ends in a retryable `upstream_unavailable` (503). Every graph query is
cut off after 6 seconds; ChromaDB fails in about 5. The service starts without either and recovers when they return.
`/health` asks both stores and answers 503 with `status: degraded` and which one is down; compose uses it as the
container's health check.

## Running it

Settings come from `ai-service/.env` (see `ai-service/.env.example`): `GEMINI_API_KEY`, `GEMINI_MODEL`
(`gemini-3.5-flash-lite`, whose free tier allows 15 requests a minute), and `RETRIEVER`. `NEO4J_PASSWORD` and `HF_TOKEN`
come from the root `.env` because other services share them. The service needs an NVIDIA GPU in Docker (it falls back to
the CPU without one, slowly). It loads about 1.6 GB of models on start.

```bash
docker compose up -d neo4j chroma ai-service
docker compose run --rm --no-deps -e RETRIEVER=fixture ai-service python -m pytest -q   # no stores needed
docker compose run --rm -e LIVE=1 ai-service python -m pytest -q tests/retrieval/test_live.py
```

## The answer stream

Every `/generate/*` call returns NDJSON stage events, a `heartbeat` after 15 s of silence, and exactly one `result` or
`error` (`contracts/schemas/stage-event.json`). A client disconnect cancels the work. For an answer the events are
`curriculum.started`, `curriculum.done`, `content.started`, `content.done`, `review.started`, `review.done`, with
`content.retry` before each retry, then `result`. A decline because the textbook has nothing skips the writing and review events; a question the writer judges to be outside school science ends after `content.done`. A declined answer has
nothing to review, so its `review` block reports a pass with full scores and one attempt.

Questions, history and passages are fenced in the prompts and named as data, so text inside them cannot change the
instructions.

## How study material is made

`app/agents/material_agent.py` runs three steps, each reported as a stage event.

1. Curriculum: the retriever returns the concept, its chapter and topic, what to learn first, and up to 6 textbook
   passages found by the concept's name and definition.
2. Content: the language model fills a fixed shape for the format (sections for notes and explanations, questions for a
   quiz, slides for a deck). Code then turns it into the contract's shape: a question with a missing or impossible
   answer is dropped, and slide text is cut to the contract's lengths.
3. Review: the same reviewer as for answers scores it on six criteria. If it fails, its issues go back into the next
   content step, at most 5 generations in all. If the last one still fails, the result says so (`review.passed=false`)
   instead of raising an error. An empty draft is not reviewed and counts as a failure.

The result cites the passages by reference only. Agents receive a `Retriever` by constructor injection and never import
`neo4j` or `chromadb`. Member B's earlier design had a separate Teaching Agent that chose how to teach a concept; the
content step's prompt does that job, so it is not a separate agent.

