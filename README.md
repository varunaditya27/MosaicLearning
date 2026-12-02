<p align="center"><img src="assets/brand/banner.svg" alt="Mosaic Learning: four coloured tiles that fit together, the name, and the tagline See how it all fits together." width="100%"></p>

<div align="center">

![Status: early development](https://img.shields.io/badge/status-early%20development-e0a800) ![Licence: MIT](https://img.shields.io/badge/licence-MIT-245fd4)

</div>

## Why

A lecture is heard once. A student who missed a point has nothing to go back to, least of all in their own language, and a teacher spends evenings turning the same lecture into notes, a quiz and slides.

Mosaic Learning turns a classroom lecture into study material for the class: notes, a quiz, slides, a plain-language explanation and a short explainer video, grounded in the school curriculum and written in the student's language. The teacher approves what reaches the class. Students can also explore a topic on their own and see how its concepts connect.

It is built for school students in science, technology, engineering and maths (STEM) subjects, and for the teachers who teach them. English is supported, and so are Hindi, Kannada, Telugu and Tamil.

## The product

Mosaic Learning is one platform with two ways in. Both end in the same place: material a student can study from, in their own language, tied to the curriculum.

### Teacher-assisted path

A teacher, Meera, has just taught photosynthesis to Class 7.

1. She records the lecture and uploads it, choosing English or an Indian language. The platform turns the audio into a transcript (the lecture written out), marks who spoke, and flags poor audio. She can edit the transcript, or paste one instead.
2. She chooses what to create (notes, a quiz, slides, an explanation, a video), the language and the classes. Nothing is generated until she confirms.
3. The platform maps the lecture to curriculum concepts and drafts each item from what she said, using the textbook as the reference. An automatic check scores each draft for accuracy, clarity and fit to the class. A draft that fails is rewritten, and one that still fails carries a visible warning.
4. Meera reviews the drafts. She approves them, or writes a note such as "too advanced, add examples", and the draft is rewritten with her note. She can publish, and later unpublish.
5. Her students see the published material in their class. Deleting the lecture removes the audio and transcript but not the published material.

### Self-learning path

A student, Arjun, joins his class with a code. He sets his class, subject and language, then picks a topic from a browsable map of the curriculum. He reads an explanation in Kannada and sees which concepts it depends on and which it leads to, including links across subjects. He can ask questions and get answers built from the curriculum with the source cited. If the textbook has nothing on a school science question, Mira answers briefly and says it is not from the textbook; any other question is declined. He can ask for notes, a quiz or slides on a topic; these are labelled AI-generated and not teacher-reviewed. His chats can be kept private or shared with the class teacher, who then sees them with his name; he is told so before a class chat starts.

### The explainer video

The video is the most distinctive output. The platform plans a sequence of scenes, each with a heading, a spoken line and a picture, and draws it with maths-style animation. There are 27 kinds of picture, such as a graph, a circuit, a molecule, a cell, a probability tree and an energy pyramid. The drawing appears as the line is spoken, with the matching part highlighted. The video can be silent or narrated, in English (Kokoro) or in Hindi, Kannada, Telugu and Tamil (a separate speech service). In English each part appears on the word that names it; in the other four languages the parts appear evenly across the narration, because that voice gives no word times.

### What the finished platform includes

- Teachers and students with separate accounts, classes and class codes.
- Lecture upload, transcription in English, Hindi, Kannada, Telugu and Tamil, and transcript editing.
- Generated notes, quizzes, slides, explanations and videos, in the student's language.
- A curriculum map of subjects, chapters, topics and concepts, with prerequisites and cross-subject links, and a textbook search behind it.
- Teacher review, approval, change requests, publishing and versions.
- Student questions with history and a private or shared switch.
- Live progress while material is generated.

The focus is STEM subjects for school students. Which classes and subjects are in the first release is still to be decided by the group.

## Principles

- Contracts first. The files in `contracts/` are the ground truth. Every unit builds against the frozen specification and the shared fixtures, so no unit waits for another.
- The teacher decides. Nothing reaches a class without the teacher's approval.
- Grounded, not invented. Answers cite the curriculum. When the textbook has nothing, Mira says so, and any general answer is labelled as not from the textbook. Passage text never leaves the AI service.
- Students are minors. No real student, teacher, chat, audio or transcript data goes into the repository, tests, logs or prompts.
- Honest about AI. Every material says it is AI-generated, and a draft that fails the automatic check carries a warning.
- Small units with one owner each. The backend, the AI agents, the data and retrieval, transcription and the web app each have one owner, so five people can build in parallel. The content engine and the speech service belong to the group.

## Architecture

<p align="center"><img src="docs/diagrams/architecture.svg" alt="The frontend talks to the backend over REST and server-sent events, and its studio talks to the content engine. The backend keeps its data in PostgreSQL and calls the AI service and the content engine. The AI service queries Neo4j for concepts and retrieves textbook passages from ChromaDB; the content engine sends lectures to the transcription service and narration text to the speech service." width="100%"></p>

The frontend talks to the backend, and its studio talks to the content engine through the web app's proxy, which tells the engine which teacher is asking. The backend owns users, classes, jobs and PostgreSQL, and calls the AI service for generation. The content engine calls the transcription service for speech to text and the speech service to speak video narration in the four Indian languages. Only the AI service touches Neo4j and ChromaDB. [`ARCHITECTURE.md`](ARCHITECTURE.md) explains the reasoning and the alternatives.

## Status

Built now: the standalone web app, content engine and transcription service. At `/studio`, upload a lecture or paste a transcript, review and edit the text, then choose notes, a quiz, slides, an explanation or video. Lectures, transcripts and lecture-linked results remain on this computer until deleted. Speaker labels are optional estimates. This standalone flow has no curriculum retrieval and is bound to localhost in Docker. Each teacher sees only their own studio jobs and recordings, and jobs survive a restart of the engine.

Also built, as a first slice of the backend on PostgreSQL: sign-up and sign-in, classes with join codes, and the review flow. When a studio job finishes it is saved to the teacher's account as drafts; "Send to my review queue" makes them waiting reviews, and "Delete results" removes the drafts. A teacher reads each material, approves and shares it with classes, stops sharing, or asks for changes (the AI service rewrites it from the feedback and a new version arrives). Slide PDFs are kept in the backend's own volume. Students read what is shared with them and take quizzes; every try is saved and scored by the server, and the teacher sees named answers with a score chart. The studio itself still talks to the content engine; the backend uses the engine to fetch finished studio jobs, keep slide PDFs and store lecture recordings. An invented demo school (3 teachers, 6 classes, 30 students, material in every review state) is one command away, and the landing page shows real engine output. Accounts and the seed commands are in [`docs/DEV-CREDENTIALS.md`](docs/DEV-CREDENTIALS.md); the look and the rules behind it are in [`docs/DESIGN-SYSTEM.md`](docs/DESIGN-SYSTEM.md).

Also built: the curriculum and Mira. The AI service holds the science curriculum for classes 6 to 10 as a hand-written concept map in Neo4j and the textbook passages in ChromaDB. Questions can be asked in English, Hindi, Kannada, Telugu or Tamil; they are translated and embedded on this computer's graphics card. Students browse the curriculum, ask Mira questions and get answers from their textbook with the pages to read, or, when the textbook has nothing on a school science question, a short general answer labelled "not from your textbook". A chat started in a class is shown to its teacher with the student's name unless the student makes it private. How it works and the measured search results are in [`docs/AI-SERVICE.md`](docs/AI-SERVICE.md).

Also built: study material from the curriculum and lectures through the backend. A student or teacher picks any concept and gets notes, an explanation, a quiz or slides written by the AI service from the textbook and checked before it is shown; a student's copy is theirs alone, a teacher's goes to their review queue. Each teacher sees only their own lectures, and processing a lecture sends it to the AI service, which writes each material from the textbook and puts it in the review queue. Signing out ends every session of that person on every device.

Narrated videos in Hindi, Kannada, Telugu and Tamil are spoken by a separate speech service (Indic Parler-TTS). All four work end to end on one fictional lecture each. The Hindi video was watched and measured; the others were checked only by their plan, review and render status (see [`docs/KNOWN-LIMITS.md`](docs/KNOWN-LIMITS.md)). All three Indian-language speech-to-text engines are in the code (IndicConformer, IndicWhisper and AudioX-South), but the benchmark that picks the default has not been run.

The plan has five phases, each finished when its exit checks are met, not on a date:

1. Contract: the interfaces and example data are written and agreed.
2. Foundation: every unit runs on its own, the database layout exists, and the speech recognition benchmark is done.
3. Core workflows: each unit implements its main requests for real.
4. Feature paths: both paths work end to end, including review, publishing and chat.
5. Integration and launch: end-to-end tests, a security pass, and a first deployment.

The detail, and who owns each unit, is in [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md).

### Run it

To run everything, configure `content-engine/.env` and `ai-service/.env` (copy each `.env.example`) for the language model, and put `HF_TOKEN` in a repository-root `.env`; its Hugging Face account must accept the terms of the speech models and of `ai4bharat/indictrans2-indic-en-dist-200M`. Never commit these files. The AI service, the transcription service and the speech service each ask Docker for an NVIDIA graphics card; the speech model's first download is described in [`speech-service/README.md`](speech-service/README.md). Load the curriculum once with the commands in [`docs/AI-SERVICE.md`](docs/AI-SERVICE.md) (the textbook PDFs go in `data/raw/`):

```bash
mkdir -p exports
docker compose up -d --build
```

Then open `http://localhost:3100`. To try sign-in, fill the database with an invented school once with `docker compose exec backend python -m app.seed_demo` (accounts and classes in [`docs/DEV-CREDENTIALS.md`](docs/DEV-CREDENTIALS.md)). `./tools/backup.sh` saves the database and the uploaded files to `backups/<date>/` while the stack is running. Audio stays local; creating materials can send the transcript to the configured AI provider. Use fictional recordings while the privacy and consent review remains open.

The open items, such as the rights to use NCERT text, are listed in [`AGENTS.md`](AGENTS.md). Gemini (`gemini-3.5-flash-lite`) is the language model for now, replacing Groq; the decision is in [`contracts/DECISIONS.md`](contracts/DECISIONS.md).

## Documentation

| Document | What it covers |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | The system design, the decisions and the alternatives that were rejected |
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
| [`docs/glossary.md`](docs/glossary.md) | Every term used in the docs, in plain words |
| [`AGENTS.md`](AGENTS.md) | The rules for every contributor and every AI coding agent |
| [`contracts/README.md`](contracts/README.md), [`contracts/DECISIONS.md`](contracts/DECISIONS.md) | The API conventions, and every decision with its reason |
| [`content-engine/README.md`](content-engine/README.md) | Running, configuring and extending the content engine |
| [`speech-service/README.md`](speech-service/README.md) | Narration in Hindi, Kannada, Telugu and Tamil: the voice, its settings and its limits |
| [`frontend/README.md`](frontend/README.md) | The web app: pages, components and styles |

The brand assets are in [`assets/brand/`](assets/brand/): the banner, the mark and the footer.

## Contributing

Read [`AGENTS.md`](AGENTS.md) and [`docs/TEAM-SPLIT.md`](docs/TEAM-SPLIT.md) before your first change. Each unit has one owner, and a change that crosses a unit needs the group's agreement first. Work happens on short-lived branches with one concern per pull request, and a change to a contract is always its own pull request.

## Licence

The code is released under the [MIT licence](LICENSE). The fonts (Lexend, Figtree and Caveat) are under the SIL Open Font Licence and the icons are Tabler Icons under the MIT licence; their licence files sit beside them. The repository holds no NCERT text, and the rights to embed it are an open item.

<p align="center"><img src="assets/brand/footer.svg" alt="Mosaic Learning: See how it all fits together." width="100%"></p>
