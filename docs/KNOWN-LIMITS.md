<div align="center">

# Known limits and gaps

What does not work yet, or works only partly, as of 2026-12-02. Fixed items are not listed.

</div>

## Search and Mira

- The relevance numbers in [`AI-SERVICE.md`](AI-SERVICE.md) come from a small test: 930 on-topic questions made from
  templates and the 20 hand-written ones, and 56 off-topic questions written for this test, in English only. The
  hand-written translations have not been checked by a native speaker. Treat the percentages as indicative.
- Nothing is certain at the borderline. The rule lets 1 of 56 off-topic questions through (a made-up claim about plants),
  and the answer step is what then has to find an answer in the passages.
- A question the textbook never states plainly gets a short general answer labelled "not from your textbook" instead of
  a decline ("what is H2O" is one). That answer comes from the language model alone: nothing checks it against a source,
  and the model decides whether the question counts as school science.
- A citation is only a passage the model named. The check does not test that each sentence is supported by the passage it
  cites.
- The checker that scores each draft is the same model family that wrote it, so its scores (for example 0.9 for
  accuracy) are opinions, not measurements of correctness. There is no set of questions with answers written by a
  teacher.
- Passage search does not filter by grade (the interface has no grade). A Class 6 student asking about magnets can get
  Class 8 passages as well.
- The question rewrite is one extra Gemini call, made only when the first search fails. If that call fails or takes over
  10 seconds, Mira declines as before.
- The chat and the content engine use the same Gemini key, so they share one usage limit. A separate key for the chat is
  possible through `ai-service/.env` and has not been set up.
- A request for fewer than 1 result raises a retrieval error (reported as 503); the API's own limits stop that value
  reaching the retriever.

## Screens

- A citation list shows one button per passage, so the page ranges of neighbouring passages overlap ("p. 148",
  "p. 148-149", "p. 149-150", ...). They are not merged into one range per chapter.
- The "Demo teacher" and "Demo student" buttons on the sign-in page fill in the accounts of the invented demo school. On a
  database without it (a fresh start), they fail until `python -m app.seed_demo` has run
  ([`DEV-CREDENTIALS.md`](DEV-CREDENTIALS.md)).

## Language

- Narrated videos work end to end in Hindi (187 seconds), Telugu, Tamil and Kannada (one fictional lecture each; the
  Telugu, Tamil and Kannada videos were not watched or listened to, only their plans, review and render status were
  checked). The narration word limits are the English ones (260 to 700) scaled by each language's speaking rate
  (`WORDS_PER_SECOND` in `content-engine/app/generate/prompts.py`), measured on one passage per language, so approximate.
  Gemini writes fewer words than asked in these languages: the videos came out near the lower limit, about 1 minute 40
  seconds to 2 minutes (139 Kannada, 170 Tamil and 182 Telugu words). Narration takes about 1 minute a scene on the GPU
  for Telugu, Tamil and Kannada, so a video takes 11 to 14 minutes. Silent animated videos in these languages have not
  been tried.
- Narration in these four languages has no word timings, so a scene's parts appear evenly across the narration, not when
  the word is spoken, and the presenter's mouth moves on estimated word times.
- The cell picture labels its seven parts in the video's language. The Hindi, Kannada, Telugu and Tamil names were
  written by the developer and no native speaker has checked them; where the school term was not known they are
  transliterations (Kannada chloroplast, Tamil cytoplasm and vacuole).
- The particle picture (solid, liquid, gas) prints the state names in English whatever the video's language. The notes
  under them follow the language (`content-engine/app/render/scenes/physics.py`).
- The speech service image is about 12.6 GB. The model download (3.6 GB) from inside Docker ran at about 0.6 MB/s on the
  development machine; copying an existing Hugging Face cache into the `speech-models` volume avoided it
  (`speech-service/README.md`).
- The interface, the concept names and the labels in the curriculum browser are in English. Only generated text, answers
  and slide text follow the chosen language.
- No native speaker has checked the Hindi, Kannada, Telugu or Tamil output.

## Running it

- Any generation job that is running when the backend restarts is failed as retryable, and one running in the content
  engine is failed the same way. The teacher starts it again; nothing resumes.
- Generation runs in threads of the backend process, one backend worker only. Nothing limits how many run at once, so
  several long lectures at once compete for the graphics card and share the one Gemini limit.
- Jobs that fail on a rate limit are retried by the language-model client, and the checker retries the writer up to 5
  times, so one request can make many calls.
- There is no automatic test run on push; the tests are run by hand.
- Studio jobs keep the lecture transcript on the engine's disk for 24 hours.

## Privacy

Not settled, and the reason the app should not be used with real students yet:

- Anyone can register as a teacher; nothing verifies it.
- A class chat is shown to the class teacher with the student's name unless the student makes it private. There is no
  retention period: chats are kept until deleted.
- Lecture transcripts are sent to the language provider and kept in the generation records. Names spoken in a lecture are
  not removed.
- There is no consent step.

## Planned, not built: a learning loop

Today the prerequisite links tell Mosaic how concepts connect, not which of them a student understands. The plan:

1. Each quiz question is tied to one concept.
2. Each try updates a per-student score for that concept, kept by the backend.
3. When a student scores low on a concept, the graph's "learn this first" links point to the earlier concept whose score
   is also low, and the app suggests revising that one first.
4. The teacher sees the same scores per class.

It needs a table in the backend, a link from every quiz question to a concept, and a screen. Only the science graph
exists, so there are no cross-subject links to follow yet. The graph is also hand-written with no review process beyond
the build script's checks.

## Not built or not tested

- Forgot password: it needs an email service, and the project has none.
- Safari-style browsers (WebKit) could not be launched on the development machine, so the app was not tested in them.
