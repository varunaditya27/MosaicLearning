<div align="center">

# Mosaic web

The web app: the studio (upload a recording or paste a transcript, choose what to create, read the results), a recording library, and sign-in with teacher and student screens.

</div>

## Run

The easiest way is Docker from the repository root: `docker compose up -d --build` (see `../content-engine/README.md`).

To run it directly instead, start the content engine (default `http://127.0.0.1:8000`) and the backend (default `http://127.0.0.1:8010`, see `../docs/DEV-CREDENTIALS.md`), then:

```bash
npm install
cp .env.example .env.local   # only if either service is not on its default address
npm run dev -- --port 3100
```

`proxy.ts` reads `BACKEND_URL` at runtime to ask the backend who is signed in. The browser only talks to this app, so no CORS setup is needed. Rewrites in `next.config.ts` forward `/api/v1/{auth,users,classes,content,teacher,conversations,curriculum}/*`, `/api/v1/context` and the backend's own jobs (ids starting `job_`: status, result, stream, cancel) to `BACKEND_URL`, and every other `/api/*` request to `CONTENT_ENGINE_URL`.

## Pages

| Address | Who | What |
|---|---|---|
| `/` | everyone | the landing page: a hero with four live tiles and a subject picker, a pinned scroll story, the same lecture in four languages, and real screens |
| `/studio` | teachers | the tool: request form, results, quiz, slides, print. Finished material can be sent to the review queue |
| `/lectures` | teachers | the teacher's own lectures as cards with status (through the backend, P29); open one in the studio |
| `/login`, `/register` | everyone | sign in or create an account. Teacher and Student tabs, a show-password button, messages under the field that needs fixing, and a panel that explains what the app does for each |
| `/teacher`, `/teacher/classes/[id]` | teachers | classes, join codes, members, shared material |
| `/teacher/reviews`, `/teacher/reviews/[id]` | teachers | the review queue; read, approve and share, stop sharing, ask for changes (a new version is made from your feedback) |
| `/teacher/curriculum` | teachers | the curriculum by class, chapter and topic, search in five languages, what each concept builds on, and material made from any concept straight into the review queue |
| `/teacher/classes/[id]/chats/[id]` | teachers | a chat a student shared with the class, read-only, with the student's name |
| `/student`, `/student/classes/[id]` | students | join with a code, a class's shared material |
| `/student/materials/[id]` | students | read a material; take a quiz and check the answers (each try is saved, and the teacher can see it) |
| `/student/learn/materials/[id]` | students | material the student made for themselves from a concept: marked AI-made and not checked by a teacher, tries not saved |
| `/student/learn` | students | the curriculum, opening on the student's class; any concept can start a question to Mira or make notes, an explanation, a quiz or slides; the student's own material is listed below |
| `/student/ask`, `/student/ask/[id]` | students | questions to Mira: answers with textbook pages, a short general answer marked "not from your textbook" when the textbook has nothing, and a plain refusal for anything outside school science, live steps with Stop, who can read the chat |

Who can open what is decided once, in `proxy.ts` (using `lib/access.mjs`), before a page is drawn or a request reaches the content engine. Signed-out visitors are sent to sign in and, after signing in, back to where they were going; students are sent to their own area; requests to the studio's services get a 401 or 403. The backend's own jobs pass through for anyone signed in; the backend checks who owns each one. `Gate` repeats the check in the browser for pages that are already open.

The layout of folders is in `../docs/DIRECTORY-STRUCTURE.md`. Demo accounts are in `../docs/DEV-CREDENTIALS.md`.

## What it does

- Sends a job to the engine, follows it over a server-sent event stream (`/api/v1/jobs/{id}/stream`), and lists the results as tiles: notes, quiz, slides, explanation, animation, narrated video.
- `Reader.tsx` shows notes and an explanation differently on purpose, because the engine makes them different. The engine enforces the Markdown shape (notes: key terms, short bullets, a remember list; explanation: prose, a `> ` comparison, numbered steps, mistakes, a closing sentence), and `results.css` styles by that shape: notes as a revision sheet of cards, an explanation as a lesson with a lead, a callout and numbered steps. The format hints in `lib/copy.ts` say what each one is for.
- Uploads recordings for transcription, shows quality and estimated speaker labels, and lets you edit and save the transcript. Saved recordings and their generated results can be reopened or deleted.
- Keeps the job id and open tab in the URL. Standalone jobs expire after 24 hours; results linked to a saved recording persist until deleted.
- Shows the automatic check for every result and marks the ones that did not pass.
- Keeps the session in an httpOnly cookie the page cannot read. `features/auth/session.tsx` is the one place that knows who is signed in, and why someone stopped being signed in (signed out here or in another tab, on all devices, or the session ended). `Gate` turns that into one address: the sign-in page with the matching message, or with `next` (path and query) to come back to.
  - A call that comes back 401 in a signed-in area leaves for sign-in without settling, so no error flashes first.
  - The session is checked again when the tab comes back into view and when the browser restores a page from its back-forward cache.
  - If the backend cannot be reached when a page opens, the page says so with Try again instead of signing the person out.
  - The proxy sends a signed-in visitor of `/login` or `/register` on before the form is drawn; `next` must be a path on this site (`safeNext` in `lib/access.mjs`). State-changing backend calls carry the `X-Requested-With: mosaic` header; the types enforce it.
- Renders the model's Markdown as plain text structure only. Images, links and HTML are dropped.
- Follows backend jobs (Mira's answers, material from a concept) with `JobProgress`: the steps, Stop, "Reconnecting…" after three failed reconnects, and "Check again" if the browser gives up on the stream. A chat answer in progress is picked up again when the chat is reopened.
- Slide headings (Example, Check, Watch out, ...) are printed in the deck's language, on screen (`features/studio/slideLabels.ts`) and in the PDF.
- Every screen handles loading, failure with Try again, empty, busy buttons and being offline; see `docs/DESIGN-SYSTEM.md`.

## Notes

- Styling is plain CSS in `styles/`, imported by `app/globals.css`: `tokens.css` (colours, fonts, spacing), `base.css`, then one file per area (`quiz.css`, `library.css`, `portal.css`, `print.css`, ...). The look is a light-only custom theme (Lexend and Figtree, with Noto Sans for Hindi, Kannada, Telugu and Tamil text). Each kind of material has one colour that follows it everywhere: yellow for reading (notes, explanation), coral for practice (quiz), blue for slides, mint for video. The generated videos use the same colours.
- Types for the content engine in `lib/api/engine.ts` are written by hand to match its responses. Types for the backend are generated: run `npm run api` after the contract changes. The generated file is committed because the Docker build cannot see `../contracts`.
- If `npm run build` fails in `/_global-error` with a `useContext` error, check that `NODE_ENV` is not set to `development` in your shell.
- The Next.js proxy buffers uploads. Its experimental body-size setting allows a 200 MiB recording plus multipart overhead; large uploads need sufficient frontend memory.

## The landing page

The landing page shows real output of the content engine, not mock-ups. `features/landing/samples.ts` and `languages.ts` hold
that output for four short invented lectures (biology, chemistry, physics, maths) and for the same lecture in Hindi, Kannada,
Telugu and Tamil. The words are the engine's own and nothing was rewritten; they are not curriculum content. The hero's
subject picker swaps the four tiles between subjects, and its quiz tile is answerable. `Story.tsx` is the one scroll story: it
pins the page and lights four sentences of one lecture in turn, each sending its tile into place.

Motion uses GSAP with ScrollTrigger and `@gsap/react` (`gsap` 3.15.1, `@gsap/react` 2.1.2, pinned; GSAP's standard "no charge"
licence of 30 April 2025, which covers commercial use, can change, so check it before a release). All of it sits behind
`gsap.matchMedia()`: with reduced motion, or below 60rem, nothing is pinned, nothing is hidden, and the story is a finished,
readable layout. The pictures in `public/landing/` are the engine's own scenes, a cropped real screen of each role, and the reel.

## Design system

The tokens, components, voice and accessibility rules are in [`docs/DESIGN-SYSTEM.md`](../docs/DESIGN-SYSTEM.md). The icons are `components/brand/Glyph.tsx`, the drawn scenes for empty, finished and failed screens are `components/brand/Art.tsx`, and `components/ui/EmptyState.tsx` is the one component that uses them. `components/ui/Failed.tsx`, `Offline.tsx` and the `busy` prop of `Button.tsx` cover the other states.
