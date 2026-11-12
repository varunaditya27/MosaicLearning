<div align="center">

# Mosaic web

The teacher screen for the content engine: paste a lecture transcript, choose what to create, read the results.

</div>

## Run

The easiest way is Docker from the repository root: `docker compose up -d --build` (see `../content-engine/README.md`).

To run it directly instead, start the content engine first (default `http://127.0.0.1:8000`), then:

```bash
npm install
cp .env.example .env.local   # only if the engine is not on the default address
npm run dev -- --port 3100
```

The browser only talks to this app. Requests to `/api/*` are forwarded to `CONTENT_ENGINE_URL` by a rewrite in `next.config.ts`, so no CORS setup is needed.

## What it does

- Sends a job to the engine, polls it every 1.5 seconds, and lists the results as tiles: notes, quiz, slides, explanation, animation, narrated video.
- Keeps the job id and open tab in the URL, so a reload shows the same results. The engine keeps jobs for 24 hours.
- Shows the automatic check for every result and marks the ones that did not pass.
- Renders the model's Markdown as plain text structure only. Images, links and HTML are dropped.

## Notes

- Styling is plain CSS in `app/`: `tokens.css` (colours, fonts, spacing), `base.css`, `globals.css`. The look is a light-only custom theme (Lexend and Figtree). Each kind of material has one colour that follows it everywhere: yellow for reading (notes, explanation), coral for practice (quiz), blue for slides, mint for video. The generated videos use the same colours.
- Types in `lib/api.ts` are written by hand to match the engine's responses. Change them together.
- If `npm run build` fails in `/_global-error` with a `useContext` error, check that `NODE_ENV` is not set to `development` in your shell.
