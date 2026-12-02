<div align="center">

# Speech service

Narration for videos in Hindi, Kannada, Telugu and Tamil. Internal to the compose network; only the content engine calls it.

</div>

## What it does

`POST /api/v1/speak` takes `{text, language}` (`language` is `hi`, `kn`, `te` or `ta`; text up to 4,000 characters) and returns a mono WAV file. `GET /api/v1/health` returns `{status, model_loaded}`. Errors are `application/problem+json` with a stable `code` and `retryable`, like the other services; validation errors are 400 and never echo the text.

English narration is not here: Kokoro speaks it inside the content engine.

The voice is [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) (AI4Bharat, Apache 2.0, 0.94 billion parameters). One voice per language, the ones its model card recommends: Divya (Hindi), Anu (Kannada), Lalitha (Telugu) and Jaya (Tamil).

How a request is spoken (`app/text.py`, `app/voice.py`):

1. The text is cut into sentences, and a sentence over 300 characters is cut again at a comma or space, because one generation tops out near 30 seconds of speech.
2. Each piece is generated alone, with the same random seed so the voice stays the same.
3. Parler has no volume setting and its level varies from one generation to the next, so every piece is scaled to the same loudness and kept from clipping. A silent result is a retryable 502.
4. The pieces are joined with 0.3 s pauses. The content engine brings the whole video's narration to -16 LUFS afterwards.

The model loads on the first request and leaves the graphics card after `SPEECH_IDLE_SECONDS` (default 120) without one. Requests are served one at a time. On a graphics card the model takes 2.4 GB in half precision, and loads in about 35 s. Speed measured on the development machine's 8 GB card, shared with the AI service: the Hindi test video took about 3.5 minutes to narrate for 187 seconds of video, which is about real time. The Telugu, Tamil and Kannada test jobs took 11 to 14 minutes in all, most of it narration at about 1 minute a scene; by the speaking-rate table (an estimate, not a measurement) that is roughly 5 times slower than the speech produced. The cause is not known. Without a graphics card it runs on the processor in full precision, about 14 times slower than real time.

The service reports no word timings. The content engine reveals a scene's parts evenly across its narration, and moves the presenter's mouth on estimated word times.

## Running it

The model is gated on Hugging Face. `HF_TOKEN` (in the repository-root `.env`) must belong to an account that accepted the terms on the model page. The 3.6 GB download happens on the first request and is kept in the `speech-models` volume. On the development machine that download ran at about 0.6 MB/s inside Docker and was much faster on the host; if yours is slow too, download the model once on the host and copy its Hugging Face cache (the `hub` folder) into the volume, then restart the service.

```bash
docker compose up -d --build speech-service
```

Settings (environment, prefix `SPEECH_`): `SPEECH_REPO` (model id) and `SPEECH_IDLE_SECONDS`. The content engine finds the service through `SPEECH_SERVICE_URL`; without it, narrated videos in these four languages are refused and silent videos still work.

Tests need neither torch nor the model:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest -q
```

## Why a service of its own

Parler pins `transformers` 4.46.1 and `tokenizers` 0.20.3, older than the AI service (4.57) and the transcription service (5.24), and Python 3.14 cannot build that `tokenizers`. The image therefore uses Python 3.12 and pins every version that was measured working together (`requirements.txt`). Parler-TTS itself is installed at a fixed commit of its repository (December 2024, the last one); the project has had no release since January 2025. The `protobuf` package is installed after the others because an audio library Parler needs asks for a version the tokenizer cannot use.

## Limits

- No native speaker has checked the voices or the Hindi, Kannada, Telugu and Tamil sentences used to test them.
- The model card's own native-speaker scores are 88 (Kannada), 88.5 (Telugu), 85 (Hindi) and 75 (Tamil).
- Half precision on the graphics card is what the approved listening samples used; full precision on the processor was only checked for silence and clipping, not by ear.
- The voice may differ a little from one sentence to the next.
