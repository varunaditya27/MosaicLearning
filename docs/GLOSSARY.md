<div align="center">

# Glossary

The terms used across the docs, in plain words. Where a term names a tool or a standard, the link goes to its official page.

</div>

## The product

| Term | Meaning |
|---|---|
| Material | One piece of study content made from a lecture: notes, a quiz, slides, an explanation or a video. |
| Content engine | The standalone service in `content-engine/` that turns a transcript into material. |
| Transcript | The lecture as text. Example: a teacher's 40-minute talk on photosynthesis, written out. |
| Scene | One step of the explainer video: a heading, a spoken line and a picture, such as a graph or a molecule. |
| Narration | The spoken line of a scene. |
| Review Agent | The step that scores a draft for accuracy, clarity and fit to the class before anyone sees it. |
| Grounded | Backed by the curriculum. An answer is grounded when it came from textbook passages the system retrieved, with citations, not from the model's memory alone. An ungrounded answer is general knowledge and is labelled "Not from your textbook". |
| NCERT | The National Council of Educational Research and Training, which publishes the school textbooks the curriculum is built on. [ncert.nic.in](https://ncert.nic.in) |
| Class 7 | A school year in the Indian system, used in the examples. |

## The pieces and how they talk

| Term | Meaning |
|---|---|
| Service | A program that runs on its own and answers requests from other programs. Mosaic Learning has three planned services and one web app. |
| API | The list of requests a service accepts and the replies it gives. |
| REST | A common style of API where each request is an address plus an action such as read or create. |
| Contract | The written, exact description of an API (paths, fields, errors) that two teams agree on before building. Here: the files in `contracts/`. |
| OpenAPI | A standard file format for describing a REST API. [openapis.org](https://www.openapis.org) |
| JSON Schema | A standard way to describe the shape of a JSON document, so it can be checked. [json-schema.org](https://json-schema.org) |
| Fixture | An example request or reply kept as a file so a team can build against it before the real service exists. Here they are invented, never real data. |
| Test double | A stand-in used in tests instead of the real thing, such as a fake language model. |
| Job | A long task (generating material takes minutes) that the backend starts, tracks and reports on. |
| Idempotency key | A unique label sent with a request so that sending it twice creates one job, not two. |
| Server-sent events (SSE) | A way for a server to push a stream of small updates to the browser over one open connection. Used to show progress. [MDN](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events) |
| NDJSON | Newline-delimited JSON: one JSON object per line, so a long reply can arrive piece by piece. [ndjson-spec](https://github.com/ndjson/ndjson-spec) |
| Problem details | The standard shape for an error reply (`application/problem+json`), with a stable `code` the program can act on. [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) |
| Proxy | A server that forwards requests. The web app forwards `/api/*` to the backend so the browser sees one address. |
| Docker Compose | A tool that starts several containers (packaged programs) together from one file. [docs.docker.com](https://docs.docker.com/compose/) |
| Volume | A folder that containers share or keep between restarts. Here it holds lecture audio. |

## Language models and retrieval

| Term | Meaning |
|---|---|
| Language model (LLM) | A program that writes text from a prompt. Here: Gemini. [ai.google.dev](https://ai.google.dev/gemini-api/docs) |
| Prompt | The instructions and text sent to the language model. |
| Token | A small chunk of text (roughly a word fragment) that a model reads and writes. Limits and prices are counted in tokens. |
| Rate limit | A cap on how much a key may use in a period. When it is hit the provider answers with an error and the caller must wait. |
| Agent | One step in the pipeline with a single job. Here: Curriculum, Teaching, Content and Review. |
| Retrieval | Looking up the passages most relevant to a question before the model answers. |
| Embedding | A list of numbers that stands for the meaning of a text, so texts with similar meaning sit close together. |
| Vector store | A database that finds the closest embeddings quickly. Here: ChromaDB. [docs.trychroma.com](https://docs.trychroma.com) |
| Knowledge graph | A database of things and the links between them. Here: Neo4j holds concepts and how they relate (prerequisite, related, cross-subject). [neo4j.com/docs](https://neo4j.com/docs/) |
| Concept | One idea in the curriculum, such as photosynthesis, with a stable short name (a slug) that survives re-ingestion. |
| Ingestion | The offline job that reads the textbooks, cuts them into chunks, makes embeddings and loads them into the stores. |
| Citation | A reference to a textbook source (title, chapter, page). The passage text itself never leaves the AI service. |
| Chunk | A piece of a chapter, here about 200 words ending on a sentence, that is embedded and searched as one unit. |
| Cosine similarity | How alike two embeddings are, from about 0 (unrelated) to 1 (same meaning). Search scores here are cosine similarities. |
| Relevance threshold | The score below which a search result is treated as no match, so the app does not present it as coming from the textbook. Chosen from measurements (`docs/AI-SERVICE.md`). |
| Query translation | Turning a question in Hindi, Kannada, Telugu or Tamil into English before searching the English textbooks. Here: IndicTrans2 from AI4Bharat, run locally. [huggingface.co/ai4bharat](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M) |
| Qwen3-Embedding | The embedding model used here, 0.6 billion parameters, run on the local graphics card. [huggingface.co/Qwen](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) |
| Gated model | A model whose download needs an account that has accepted its terms; the account's token goes in `HF_TOKEN`. |

## Speech

| Term | Meaning |
|---|---|
| ASR | Automatic speech recognition: turning audio into text. |
| Whisper | A speech recognition model; `faster-whisper` is a fast implementation of it. [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) |
| Diarization | Working out who spoke when, for example teacher versus student. The labels are a hint, not a certainty. [pyannote.audio](https://github.com/pyannote/pyannote-audio) |
| WER | Word error rate: the share of words a transcript gets wrong compared with a correct one. Lower is better. |
| Real-time factor | Processing time divided by audio length. Under 1 means faster than the audio plays. |
| Kokoro | The text-to-speech model that speaks the video narration. [github.com/hexgrad/kokoro](https://github.com/hexgrad/kokoro) |
| Indic Parler-TTS | The text-to-speech model, from AI4Bharat, that speaks the video narration in Hindi, Kannada, Telugu and Tamil. [huggingface.co/ai4bharat/indic-parler-tts](https://huggingface.co/ai4bharat/indic-parler-tts) |
| Speech service | The container that runs Indic Parler-TTS. Only the content engine calls it. |
| Speaking rate | Words spoken per second in a language; the video word limits are scaled by it (Hindi 1.95, Kannada 1.37, Telugu 1.56, Tamil 1.67, English 2.6, measured on one passage each). |
| Manim | A library that draws maths-style animations from code; the video scenes are made with it. [docs.manim.community](https://docs.manim.community) |

## Building the code

| Term | Meaning |
|---|---|
| FastAPI | The Python framework the services are written with. [fastapi.tiangolo.com](https://fastapi.tiangolo.com) |
| Next.js | The framework the web app is written with. [nextjs.org](https://nextjs.org) |
| PostgreSQL | The main database for users, classes, jobs and content. Only the backend uses it. [postgresql.org](https://www.postgresql.org) |
| Migration | A versioned script that changes the database layout. |
| ORM | A library that lets code read and write database rows as ordinary objects. The backend uses SQLAlchemy. [sqlalchemy.org](https://www.sqlalchemy.org) |
| Alembic | The tool that writes and runs SQLAlchemy migrations. [alembic.sqlalchemy.org](https://alembic.sqlalchemy.org) |
| Draft | Material saved to a teacher's account when a studio job finishes, before they send it to the review queue. Students never see drafts. |
| Quiz try | One go at a quiz by one student. Every try is saved, and the server works out the score. |
| Lecture | What a teacher uploads or pastes: the audio, or its text. The words they say are the lecture text. |
| Glyph | A small drawn icon in the product's tile style. |
| Seed data | Invented starting data loaded into a development database so the screens have something to show. |
| Typed client | Code that calls an API with its request and reply shapes checked by the compiler. Ours is generated from the OpenAPI file with openapi-typescript and openapi-fetch. [openapi-ts.dev](https://openapi-ts.dev) |
| Cookie (httpOnly) | A small value the browser stores and sends back. `httpOnly` means page scripts cannot read it, which keeps login tokens out of reach. |
| CSRF header | A required request header (`X-Requested-With: mosaic`) that stops other websites from making a logged-in browser send changes. |
| Trunk-based | A way of working with short-lived branches merged quickly into `main`. |
| Cross-cutting change | A change that touches something another person owns, so the group must agree first. |
