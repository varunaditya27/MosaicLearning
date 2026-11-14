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
| `COOKIE_SECURE` | `true` | the contract asks for Secure cookies. Browsers accept them on `localhost` and `127.0.0.1` over plain http; set `false` for a browser that does not (Safari) |

Docker Compose passes these to the backend with the defaults above, so no `.env` is needed. To change one, set it in
the root `.env` (see `.env.example`).

## Demo accounts

Created by the seed script. All of this data is invented example data, not curriculum content.

| Role | Email | Password | What it has |
|---|---|---|---|
| Teacher | `teacher@example.com` | `mosaic123` | the class "Class 7A Science (example)", join code `K7M2QX`, three example materials (two waiting for review, one already shared) |
| Student | `student@example.com` | `mosaic123` | a member of that class |

The emails use `example.com`, a domain reserved for examples, so they can never belong to a real person. (A `.test`
address would be tidier, but the backend's email check rejects reserved top-level names such as `.test`.)

Create them with the stack running: `cd backend && .venv/bin/python -m app.seed`. It does nothing if the teacher
already exists. To start over, remove the database volume: `docker compose down -v` (this also deletes saved recordings).

## Running the backend on your machine

```bash
docker compose up -d db
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed
.venv/bin/uvicorn app.main:app --port 8010
.venv/bin/python -m pytest
```

The frontend, run with `npm run dev`, forwards backend routes to `http://127.0.0.1:8010` unless `BACKEND_URL` says
otherwise. With `docker compose up -d --build` everything runs together at `http://127.0.0.1:3100`.
