<p align="center"><img src="assets/brand/banner.svg" alt="Mosaic Learning: four coloured tiles that fit together, the name, and the tagline See how it all fits together." width="100%"></p>

<div align="center">

# Mosaic Learning

See how it all fits together.

![Status: early development](https://img.shields.io/badge/status-early%20development-e0a800) ![Licence: MIT](https://img.shields.io/badge/licence-MIT-245fd4)

</div>

## Why

A lecture is heard once. A student who missed a point has nothing to go back to, least of all in their own language, and a teacher spends evenings turning the same lecture into notes, a quiz and slides.

Mosaic Learning turns a classroom lecture into study material for the class: notes, a quiz, slides, a plain-language explanation and a short explainer video, grounded in the school curriculum and written in the student's language. The teacher approves what reaches the class. Students can also explore a topic on their own and see how its concepts connect.

It is built for school students in science, technology, engineering and maths (STEM) subjects, and for the teachers who teach them. English is supported, and so are Hindi, Kannada, Telugu and Tamil.

## Principles

- Contracts first. The files in `contracts/` are the ground truth. Every unit builds against the frozen specification and the shared fixtures, so no unit waits for another.
- The teacher decides. Nothing reaches a class without the teacher's approval.
- Grounded, not invented. Answers cite the curriculum. When the textbook has nothing, Mira says so, and any general answer is labelled as not from the textbook. Passage text never leaves the AI service.
- Students are minors. No real student, teacher, chat, audio or transcript data goes into the repository, tests, logs or prompts.
- Honest about AI. Every material says it is AI-generated, and a draft that fails the automatic check carries a warning.
- Small units with one owner each. The backend, the AI agents, the data and retrieval, transcription and the web app each have one owner, so five people can build in parallel. The content engine and the speech service belong to the group.

## What is inside

One platform, two ways in. Both end in material a student can study from, in their own language, tied to the curriculum.

- **Teacher-assisted.** A teacher uploads a recorded lecture or pastes a transcript, chooses what to create, and reviews each draft. Nothing reaches the class until she approves it, and she can ask for changes in plain words. Walkthrough: [`docs/TEACHER-ASSISTED-WORKFLOW.md`](docs/TEACHER-ASSISTED-WORKFLOW.md).
- **Self-learning.** A student joins a class with a code, browses a map of the curriculum, reads an explanation, and asks Mira questions answered from the textbook with the pages cited. Walkthrough: [`docs/SELF-LEARNING-WORKFLOW.md`](docs/SELF-LEARNING-WORKFLOW.md).
- **Outputs.** Notes, a quiz, slides, an explanation and a short animated explainer video, silent or narrated, in English, Hindi, Kannada, Telugu or Tamil.

## Architecture

<p align="center"><img src="docs/diagrams/architecture.svg" alt="The frontend talks to the backend over REST and server-sent events, and its studio talks to the content engine. The backend keeps its data in PostgreSQL and calls the AI service and the content engine. The AI service queries Neo4j for concepts and retrieves textbook passages from ChromaDB; the content engine sends lectures to the transcription service and narration text to the speech service." width="100%"></p>

The frontend talks to the backend, and its studio talks to the content engine through the web app's proxy, which tells the engine which teacher is asking. The backend owns users, classes, jobs and PostgreSQL, and calls the AI service for generation. The content engine calls the transcription service for speech to text and the speech service to speak video narration in the four Indian languages. Only the AI service touches Neo4j and ChromaDB. [`ARCHITECTURE.md`](ARCHITECTURE.md) explains the reasoning and the alternatives.

## Run it

You need Docker with Compose, an NVIDIA graphics card, a Gemini key, a Hugging Face token, and the NCERT Science textbooks for classes 6 to 10, which this repository does not contain.

```bash
git clone git@github.com:varunaditya27/MosaicLearning.git && cd MosaicLearning
mkdir -p exports
cp .env.example .env && cp ai-service/.env.example ai-service/.env && cp content-engine/.env.example content-engine/.env
# fill in HF_TOKEN and GEMINI_API_KEY, and save the textbook chapters in data/raw/ (see docs/RUNNING.md)
docker compose up -d --build
docker compose run --rm ai-service python /data/ingestion/load.py
docker compose exec backend python -m app.seed_demo
```

Then open `http://localhost:3100`. The full guide, the model terms to accept, and fixes for common errors are in [`docs/RUNNING.md`](docs/RUNNING.md).

## Status

Early development. Every unit is built and runs together in Docker; the tests of the backend, content engine and web app pass. What is missing or only partly done, such as the unchecked Indian-language output, the privacy review and the missing continuous integration, is listed in [`docs/KNOWN-LIMITS.md`](docs/KNOWN-LIMITS.md). Do not use it with real students yet.

## Documentation

| Document | What it covers |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | The system design, the decisions and the alternatives that were rejected |
| [`docs/RUNNING.md`](docs/RUNNING.md) | Running the stack on your machine, from a fresh clone, including the textbooks and the curriculum load |
| [`docs/samples/`](docs/samples/) | Fifteen invented lectures to try the studio with |
| [`docs/BACKEND-API.md`](docs/BACKEND-API.md) | The backend service: users, jobs, review and publishing |
| [`docs/AI-SERVICE.md`](docs/AI-SERVICE.md) | The AI service: the curriculum map, textbook search, Mira's answers and the measured results |
| [`docs/KNOWN-LIMITS.md`](docs/KNOWN-LIMITS.md) | What does not work yet or works only partly |
| [`docs/TRANSCRIPTION-SERVICE.md`](docs/TRANSCRIPTION-SERVICE.md) | Speech to text for English and Indian languages |
| [`docs/TEACHER-ASSISTED-WORKFLOW.md`](docs/TEACHER-ASSISTED-WORKFLOW.md) | From a recorded lecture to published material |
| [`docs/SELF-LEARNING-WORKFLOW.md`](docs/SELF-LEARNING-WORKFLOW.md) | How a student explores and learns a topic |
| [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md) | Who owns what, the phases, and where to start by role |
| [`docs/DIRECTORY-STRUCTURE.md`](docs/DIRECTORY-STRUCTURE.md) | Where every file goes |
| [`docs/DEV-CREDENTIALS.md`](docs/DEV-CREDENTIALS.md) | The fixed development passwords, the demo school and how to run the backend |
| [`docs/DESIGN-SYSTEM.md`](docs/DESIGN-SYSTEM.md) | The tokens, components, voice and accessibility rules of the web app |
| [`docs/COMPANION.md`](docs/COMPANION.md) | The mascot: where it appears and how to replace it |
| [`docs/GLOSSARY.md`](docs/GLOSSARY.md) | Every term used in the docs, in plain words |
| [`AGENTS.md`](AGENTS.md) | The rules for every contributor and every AI coding agent |
| [`contracts/README.md`](contracts/README.md), [`contracts/DECISIONS.md`](contracts/DECISIONS.md) | The API conventions, and every decision with its reason |
| [`content-engine/README.md`](content-engine/README.md) | Running, configuring and extending the content engine |
| [`speech-service/README.md`](speech-service/README.md) | Narration in Hindi, Kannada, Telugu and Tamil: the voice, its settings and its limits |
| [`frontend/README.md`](frontend/README.md) | The web app: pages, components and styles |

The brand assets are in [`assets/brand/`](assets/brand/): the banner, the mark and the footer.

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md), [`AGENTS.md`](AGENTS.md) and [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md) before your first change. Report security problems as described in [`SECURITY.md`](SECURITY.md). Each unit has one owner, and a change that crosses a unit needs the group's agreement first. Work happens on short-lived branches with one concern per pull request, and a change to a contract is always its own pull request.

## Licence

The code is released under the [MIT licence](LICENSE). The fonts (Lexend, Figtree and Caveat) are under the SIL Open Font Licence and the icons are Tabler Icons under the MIT licence; their licence files sit beside them.

<p align="center"><img src="assets/brand/footer.svg" alt="Mosaic Learning: See how it all fits together." width="100%"></p>
