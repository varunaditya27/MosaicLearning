<div align="center">

# Running Mosaic Learning locally

From a fresh clone to the app on `http://localhost:3100`.

</div>

## What you need

| Need | Why | Check |
|---|---|---|
| Docker with Compose v2 | Everything runs in containers | `docker compose version` |
| An NVIDIA graphics card, its driver, and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) | The transcription, speech and AI services reserve the card in `docker-compose.yml`. About 8 GB of card memory is enough: each service loads its model only while it works | `nvidia-smi` on the host, and `docker run --rm --gpus all ubuntu nvidia-smi` |
| Plenty of free disk | The images are large (the speech image alone is about 12.6 GB) and the models are downloaded once. I did not measure the total | `df -h` |
| A Gemini API key | Writes and checks every material and Mira's answers. Get one in [Google AI Studio](https://aistudio.google.com/) | none |
| A Hugging Face access token | Four models are gated: you must accept each model's terms on its page, with the account that owns the token | see step 2 |
| The NCERT Science textbooks for classes 6 to 10 | The curriculum search and Mira's answers read them. They are not in this repository | step 4 |

There is no mode without a graphics card. Without one, the services that can fall back to the processor run very slowly,
and `docker compose up` still asks Docker for the card.

## 1. Clone

```bash
git clone git@github.com:varunaditya27/MosaicLearning.git
cd MosaicLearning
mkdir -p exports
```

## 2. Configure

Three files, none of them committed.

```bash
cp .env.example .env
cp ai-service/.env.example ai-service/.env
cp content-engine/.env.example content-engine/.env
```

| File | Set |
|---|---|
| `.env` | `HF_TOKEN`, a token from your Hugging Face account settings |
| `ai-service/.env` | `GEMINI_API_KEY` |
| `content-engine/.env` | `GEMINI_API_KEY` (the same key works; they then share one usage limit) |

On Hugging Face, open each page below while signed in with the token's account and accept its terms. The model downloads
fail with a 401 or 403 until you do.

- [`pyannote/speaker-diarization-community-1`](https://huggingface.co/pyannote/speaker-diarization-community-1): who spoke when
- [`ai4bharat/indic-conformer-600m-multilingual`](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual): Indian-language speech to text
- [`ai4bharat/indictrans2-indic-en-dist-200M`](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M): turns Hindi, Kannada, Telugu and Tamil questions into English for search
- [`ai4bharat/indic-parler-tts`](https://huggingface.co/ai4bharat/indic-parler-tts): narration in the four Indian languages

The development passwords for the database and the session key have working defaults (see
[`DEV-CREDENTIALS.md`](DEV-CREDENTIALS.md)). They are public, so change them before you put real data anywhere.

## 3. Start the stack

```bash
docker compose up -d --build
docker compose ps
```

The first build takes a long time (large images). The first use of each model downloads it once into a Docker volume:
embeddings about 1.2 GB, English speech to text about 1.9 GB, the Indic engines 1.5 to 3 GB each, the narration model 3.6 GB.
The narration download is slow inside Docker on some machines; [`speech-service/README.md`](../speech-service/README.md) has a faster way.

Every service is `healthy` when ready. Only the web app is published, at `http://localhost:3100` (change the port with
`FRONTEND_PORT` in `.env`).

## 4. Add the textbooks and build the curriculum

Mira and the curriculum browser need two databases filled from the textbooks: Neo4j holds the concept map, ChromaDB holds
the passages. Until you do this they are empty and Mira declines every question.

The textbooks are NCERT's, and this repository does not carry them (the rights to redistribute them are an open item in
[`AGENTS.md`](../AGENTS.md)). Download them yourself from NCERT's textbook page, [ncert.nic.in/textbook.php](https://ncert.nic.in/textbook.php)
(not checked from the machine that wrote this guide: if the page has moved, search for "NCERT textbooks PDF"), for
Science in classes 6, 7, 8, 9 and 10. Choose the edition whose chapter titles match the ones in
`data/graph/seeds/grade6.py` to `grade10.py`. A different edition changes the chapters and breaks the concept map.

Save one PDF per chapter, with these exact names. `NN` is the chapter number as the seed lists it, with two digits.

| Folder | Chapters |
|---|---|
| `data/raw/class6-science/` | `chapter-01.pdf` to `chapter-12.pdf` |
| `data/raw/class7-science/` | `chapter-01.pdf` to `chapter-12.pdf` |
| `data/raw/class8-science/` | `chapter-01.pdf` to `chapter-13.pdf` |
| `data/raw/class9-science/` | `chapter-01.pdf` to `chapter-13.pdf` |
| `data/raw/class10-science/` | `chapter-01.pdf` to `chapter-13.pdf` |

`data/raw/` is ignored by git, so the files stay on your machine. The loader needs all 63 files: it reads every chapter
the concept map names, a missing one stops the load, and nothing already in the databases is replaced.

Then load, with the stack running:

```bash
docker compose run --rm ai-service python /data/ingestion/load.py
```

What the loader does, in order:

1. Reads the concept map from `data/graph/seeds/ncert-science.json` (committed, written by hand).
2. Reads each chapter PDF page by page, drops the printer's lines, and keeps the page number printed in the book.
3. Splits each chapter into passages of about 200 words, ending on a sentence.
4. Embeds the passages and concepts on the graphics card (an embedding turns text into numbers so that similar meanings sit close together).
5. Builds the new ChromaDB collections under temporary names, replaces the graph in one transaction, checks the counts, and only then swaps the collections in. A failed load leaves the old data in place.

It takes a few minutes on a graphics card. Run it again any time; concept ids never change. After editing a
`data/graph/seeds/gradeN.py` file, run `python3 data/ingestion/build_seed.py` on the host first to rebuild the seed JSON.

Check it worked: `docker compose ps` shows `ai-service` healthy (its health check asks both databases), and the
curriculum page in the app lists Class 6 to 10 Science. More in [`AI-SERVICE.md`](AI-SERVICE.md).

## 5. Try it

Fill the database with an invented school (3 teachers, 6 classes, 30 students):

```bash
docker compose exec backend python -m app.seed_demo
```

The accounts and the sign-in buttons are in [`DEV-CREDENTIALS.md`](DEV-CREDENTIALS.md). Sample lectures to paste into the
studio are in [`docs/samples/`](samples/).

## Everyday commands

| Task | Command |
|---|---|
| Stop, keeping data | `docker compose down` |
| Stop and delete all data | `docker compose down -v` |
| Logs of one service | `docker compose logs -f backend` |
| Save the database and uploaded files | `./tools/backup.sh` (writes to `backups/<date>/`) |
| Backend tests (database must be up) | `docker compose up -d db`, then `cd backend && .venv/bin/python -m pytest -q tests` |
| Content engine tests | `cd content-engine && .venv/bin/python -m pytest -q tests` |
| Web app tests | `cd frontend && npm test` |
| AI service tests without the databases | `docker compose run --rm --no-deps -e RETRIEVER=fixture ai-service python -m pytest -q` |

Each unit's own README or doc says how to create its virtual environment.

## Problems

- A model download ends in 401 or 403: you have not accepted that model's terms with the account behind `HF_TOKEN`.
- `could not select device driver "nvidia"`: the NVIDIA Container Toolkit is not installed, or Docker was not restarted after installing it.
- Mira declines everything: step 4 has not run, or ran against an empty `data/raw/`.
- A Gemini error that mentions rate limits: the free tier allows few requests a minute. Retry, or use a key with a higher limit.
- Writing to `./exports` is refused on Fedora or RHEL: the compose file already adds the `:z` flag for that; check that `exports/` exists and you own it.
