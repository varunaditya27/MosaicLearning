<div align="center">

# Development credentials

Fixed, easy passwords for running Mosaic Learning on your own machine. Never use them anywhere else.

</div>

Everything here is for local development. The values are public (they are in this file and in `docker-compose.yml`), so
nothing that holds real data may ever use them. Before any real deployment, change every value and keep the new ones
in an untracked `.env`.

## Database (PostgreSQL)

| Setting | Value |
|---|---|
| User | `mosaic` |
| Password | `mosaic` |
| Database | `mosaic` |
| Address inside Docker | `db:5432` |
| Address from your machine | `127.0.0.1:5440` (change with `DB_PORT` in `.env`) |
| Connection string | `postgresql+psycopg://mosaic:mosaic@127.0.0.1:5440/mosaic` |

The database port is published on `127.0.0.1` only, so other computers cannot reach it. Port 5440 is used because
5432 to 5434 are often taken by other projects. The tests create and drop a second database, `mosaic_test`, on the same
server.

Open a database shell: `docker compose exec db psql -U mosaic -d mosaic`.

## Backend settings

| Setting | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | the connection string above | where the backend stores data |
| `SECRET_KEY` | a fixed development value | signs the session cookies; anyone who knows it can forge a login |
| `ENGINE_URL` | `http://127.0.0.1:8000` (compose sets `http://engine:8000`) | the generation service the backend calls: the content engine |
| `COOKIE_SECURE` | `true` | the contract asks for Secure cookies. Browsers accept them on `localhost` and `127.0.0.1` over plain http; set `false` for a browser that does not (Safari) |

The seeded materials carry a short invented lecture, so "Ask for changes" works on them and calls the real language
model. It needs the content engine running with its model key.

Docker Compose passes these to the backend with the defaults above, so no `.env` is needed. To change one, set it in
the root `.env` (see `.env.example`).

## Demo accounts

Created by the seed scripts. All of this data is invented example data, not curriculum content. Every account uses the
password `mosaic123`.

| Role | Email | Name |
|---|---|---|
| Teacher | `teacher@mosaic.test` | Ms. Rao |
| Teacher | `iyer@mosaic.test` | Mr. Iyer |
| Teacher | `das@mosaic.test` | Ms. Das |
| Student | `student@mosaic.test` | Asha |
| Students | `student01@mosaic.test` to `student29@mosaic.test` | invented names |

The emails end in `.test`, a name reserved for testing, so they can never belong to a real person. The backend's
email check normally rejects reserved names, so `app/schemas/auth.py` switches that check to allow them.

The classes, with the students who belong to each. `student03` is in two classes of the same grade, as are `student06` and
`student07`; `student29` has not joined any class, so you can see the empty screen.

| Class | Teacher | Join code | Students |
|---|---|---|---|
| Class 7A Science (example) | Ms. Rao | `K7M2QX` | Asha, `student01` to `student05` |
| Class 8A Science (example) | Ms. Rao | `R8H3TW` | `student06` to `student10` |
| Class 6A Mathematics (example) | Mr. Iyer | `M6P4JC` | `student16` to `student20` |
| Class 8B Mathematics (example) | Mr. Iyer | `Q9D5VN` | `student11` to `student15`, `student06`, `student07` |
| Class 7B English (example) | Ms. Das | `B7F2XK` | `student21` to `student24`, `student03` |
| Class 9A English (example) | Ms. Das | `T4W8ZH` | `student25` to `student28` |

Each class has two example topics in four formats (notes, quiz, slides, explanation), except 7A, which has one new topic on top of
the small seed's materials. In every class the first topic has its notes, quiz and slides approved and shared, and its
explanation waiting for review. The second topic shows the other states a person can meet:

- Ms. Rao, 8A: the notes had changes asked for, and a revised version is waiting, with a completed revision job. One slide
  deck failed the automatic check.
- Mr. Iyer, 6A: a request for changes whose job failed, so the quiz is back waiting for review with the feedback kept. The
  first topic's quiz is shared with two classes (6A and 8B). In 8B the second topic is approved, but only its notes and
  quiz are shared.
- Ms. Das, 7B: the second topic's four materials are drafts, saved from the studio and not yet sent for review. In 9A the
  second topic waits for review.
- 79 quiz tries by the students of the classes a quiz is shared with, with different scores, several tries each and typed answers.

Slide decks have no PDF (the seed does not call the generation service), and there are no student chats or recordings,
because those are not in the backend database yet.

Create all of it with the stack running: `docker compose exec backend python -m app.seed_demo`. It does nothing if the
school is already there, and it builds on the small seed in `app/seed.py` (Ms. Rao, Asha and class 7A), which the tests use.
To start over, run `docker compose exec backend python -m app.seed_demo --reset`. That deletes only the accounts ending in
`@mosaic.test`, with their classes, materials, reviews, quiz tries and PDF files, then makes the school again. Real
accounts are never touched. To wipe everything, remove the database volume: `docker compose down -v` (this also deletes
saved recordings).

## Running the backend on your machine

```bash
docker compose up -d db
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed_demo
.venv/bin/uvicorn app.main:app --port 8010
.venv/bin/python -m pytest
```

The frontend, run with `npm run dev`, forwards backend routes to `http://127.0.0.1:8010` unless `BACKEND_URL` says
otherwise. With `docker compose up -d --build` everything runs together at `http://127.0.0.1:3100`.
