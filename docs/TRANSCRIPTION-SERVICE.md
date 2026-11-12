<div align="center">

# Transcription service

Speech to text, speaker detection and quality scoring.

</div>

## Overview

The Transcription Service converts teacher classroom lectures into structured transcripts. 
It reads the audio Backend saved on the shared volume, runs ASR and speaker diarization, scores
confidence and flags quality, enabling the teacher-assisted learning path.

## Purpose

Who uses it? Backend API (internal)  
What it does? Audio → Transcript with timestamps, speakers, confidence  
Why separate? Resource-intensive; scales/fails independently from API  

## Architecture

<p align="center"><img src="diagrams/transcription-service.svg" alt="The backend calls the transcription service. It runs speech recognition engines, separates speakers, and reads audio from a shared volume." width="100%"></p>

Responsibilities
- Reads audio from the shared volume (written by Backend)
- ASR model selection (`english` or `indic`, chosen by teacher toggle)
- Speech-to-text conversion
- Speaker diarization (separate speakers)
- Segment-level confidence scores
- Metadata extraction (duration, detected languages)
- Quality flagging (good/fair/poor)
- Error handling and quality gates
- Job state kept on disk/in memory only. No database access; Backend stores results

## Processing Pipeline

The file layout of `transcription-service/` is in `docs/DIRECTORY-STRUCTURE.md` Section 6.

```
1. Job submitted (audio path on shared volume)
   ↓
2. Select engine (`english`, or `indic` + language)
   ↓
3. ASR Processing
   ↓
4. Speaker Diarization
   ↓
5. Segment Confidence Scoring
   ↓
6. Metadata Extraction
   ↓
7. Quality Flagging
   ↓
8. Return Transcript to Backend
```

## API Summary

> `contracts/openapi/transcription.yaml` is the authority. This is a map of it. Each job is one
> lecture; there is at most one active job per `lecture_id` (a second submission gets 409), and results
> are kept for 24 h after completion. Audio up to 90 minutes is accepted.

### Job Submission
```
POST /api/v1/transcribe
{
  "lecture_id": "lec_<id>",
  "audio_path": "/storage/lectures/{teacher_id}/{lecture_id}.{ext}",
  "model": "english | indic",
  "language": "en | hi | kn | te | ta",
  "engine": "optional engine override (indic path)",
  "speaker_detection": true
}

Response:
{
  "job_id": "transcribe_job_abc123",
  "lecture_id": "lec_<id>",
  "status": "queued"
}
```
(HTTP 202.)

### Status Check
```
GET /api/v1/transcribe/{job_id}

Response:
{
  "job_id": "...",
  "lecture_id": "...",
  "status": "queued | processing | completed | failed | cancelled",
  "progress": 45,
  "message": "Transcribing segment 3 of 8",
  "error": { ... }   // only when failed: problem+json with code `transcription_failed`
}
```

### Health
```
GET /api/v1/health
```

### Cancel
```
DELETE /api/v1/transcribe/{job_id}     # 204; stops a running job or discards a finished result
```

### Result Retrieval
```
GET /api/v1/transcribe/{job_id}/result

Response:
{
  "job_id": "...",
  "lecture_id": "...",
  "transcription": {
    "full_text": "The process of...",
    "segments": [
      {
        "id": 1,
        "text": "The process",
        "start_time_ms": 0,
        "end_time_ms": 1000,
        "speaker": "teacher",
        "confidence": 0.92
      }
    ]
  },
  "metadata": { ... }   // see "Transcript Output Format" below
}
```
(HTTP 409 `conflict` until the job is `completed`.)

## ASR Models (MVP Research Phase)

### Two Independent Models

Model 1: English Transcription
- Purpose: Lectures in English or English-dominant
- Default: `faster-whisper` large-v3 (self-hosted)
- Accuracy and code-switching behaviour: to be verified in the Phase 1 benchmark

Model 2: Indian Language Transcription
- Purpose: Lectures in Hindi, Kannada, Telugu, Tamil
- Pluggable engines, all kept available for testing; the Phase 1 benchmark picks the default:
  - AI4Bharat IndicConformer-600M multilingual (MIT license, 22 languages)
  - AI4Bharat IndicWhisper (Whisper fine-tune; best on most Vistaar benchmarks)
  - Jivi AudioX-South (Tamil, Telugu, Kannada, Malayalam)
- Accuracy: measured on the team's own samples (WER, real-time factor, memory, timestamp support)

### Teacher Selection
- No automatic language detection in MVP
- Teacher explicitly selects "English" or "Indian Language" with a toggle in the frontend
- `model: english` implies `language: en`; `model: indic` requires `language` ∈ hi, kn, te, ta
- `engine` values for the Indic path: `indic-conformer`, `indic-whisper`, `audiox-south`. The field is a hidden developer override; teachers only choose English / Indian Language + the language, and the benchmark-chosen default is used otherwise
- Simple, unambiguous

### Research Tasks (Phase 1)
- [ ] Evaluate faster-whisper large-v3 (English)
- [ ] Evaluate IndicConformer, IndicWhisper, AudioX-South (hi/kn/te/ta)
- [ ] Check whether each Indic engine provides segment/word timestamps (IndicConformer: yes, from its CTC path)
- [ ] Test on sample lectures with accents/noise/code-switching (>=5 per language)
- [ ] Document setup and performance in a benchmark report

## Transcript Output Format

### Full Transcript Example
```json
{
  "job_id": "...",
  "lecture_id": "...",
  "transcription": {
    "full_text": "The process of photosynthesis is how plants...",
    "segments": [
      {
        "id": 1,
        "text": "The process of photosynthesis",
        "start_time_ms": 0,
        "end_time_ms": 3500,
        "speaker": "teacher",
        "confidence": 0.94
      },
      {
        "id": 2,
        "text": "is how plants convert light energy",
        "start_time_ms": 3500,
        "end_time_ms": 7200,
        "speaker": "teacher",
        "confidence": 0.91
      },
      {
        "id": 3,
        "text": "into chemical energy",
        "start_time_ms": 7200,
        "end_time_ms": 9500,
        "speaker": "student",
        "confidence": 0.78
      }
    ]
  },
  "metadata": {
    "duration_seconds": 1245,
    "model_used": "english",
    "engine": "faster-whisper",
    "language": "en",
    "speakers_detected": 3,
    "detected_languages": ["en"],
    "overall_confidence": 0.88,
    "quality_flag": "good",
    "noisy_segments": [
      {"segment_id": 15, "severity": "medium"}
    ]
  }
}
```

### Key Fields

| Field | Purpose |
|-------|---------|
| segments.text | Transcribed text for this segment |
| segments.start_time_ms | When segment starts (reference audio) |
| segments.end_time_ms | When segment ends |
| segments.speaker | "teacher", "student", "background" (pyannote returns anonymous speakers; the role labeller picks the teacher, by default the speaker with the most speaking time; a heuristic, so treat as a hint. See "Speaker Diarization") |
| segments.confidence | 0-1 score for accuracy |
| metadata.overall_confidence | 0-1 average across all segments |
| metadata.quality_flag | "good" (>85%), "fair" (70-85%), "poor" (<70%) |
| metadata.detected_languages | Languages reported by the engine, informational only (may be empty on some Indic engines); the language used is the one the teacher selected |

## Quick Start

### Local Setup
```bash
cd transcription-service
python3.11 -m venv .venv   # 3.11+; tested on 3.12
.venv/bin/pip install -r requirements-dev.txt

# Set environment
export STORAGE_PATH=/path/to/local/storage   # maps the contract's /storage/... paths
export JOB_DIR=/tmp/transcription-jobs
export HF_TOKEN=...   # pyannote models are gated on Hugging Face (accept the model terms first)

# Run
.venv/bin/uvicorn app.main:app --reload --port 8002

# Tests (fake engines, generated audio; no real recordings)
.venv/bin/python -m pytest            # fast suite
.venv/bin/python -m pytest -m slow    # also runs real faster-whisper (tiny.en) on macOS `say` speech
```

### Docker
Not in `docker-compose.yml` yet (Member A adds it; see Deployment). When added, it is internal only:
compose does not publish port 8002 to the host.

## Processing Details

### Audio Storage
- Input Path: `/storage/lectures/{teacher_id}/{lecture_id}.{ext}` (shared volume, written by Backend)
- Temp Processing: Service reads from input path
- Output: Transcript returned over HTTP; Backend stores it in PostgreSQL

### ASR Processing
```python
from faster_whisper import WhisperModel

model = WhisperModel("large-v3")  # English path
segments, info = model.transcribe(audio_file)

# Indic path: an engine interface with IndicConformer / IndicWhisper / AudioX implementations
```

IndicConformer (`app/engines/indic_conformer.py`, built; the other two Indic engines are not yet):
- Model `ai4bharat/indic-conformer-600m-multilingual` at a pinned revision (MIT; gated, so accept its
  terms with the account behind `HF_TOKEN`). The model repo's own loader needs `transformers` and
  `trust_remote_code`; the service does not run it. It runs the same steps with torch and onnxruntime:
  TorchScript preprocessor, ONNX encoder, ONNX CTC decoder, greedy, with the language's vocabulary mask.
- Model files live in `INDIC_CONFORMER_DIR` and are downloaded there on first load if missing. They must be
  real files: onnxruntime 1.31 refuses the model's external weights when reached through the Hugging Face
  cache's symlinks.
- Audio is cut at Silero VAD speech regions (bundled with faster-whisper) into chunks of at most
  `INDIC_CHUNK_MAX_SECONDS` (10). Long inputs silently lose words: in a spike on synthetic Hindi, a single
  30 s pass dropped most of seconds 4-15, and the character error rate was 3.0% with 10 s chunks against
  29.5% with 30 s chunks. One ASR segment per chunk.
- Word timestamps from the CTC path, 80 ms per encoder frame (measured). Confidence: mean, over a
  chunk's words, of each word's mean token probability.
- The output has no punctuation, so speaker alignment splits sentences at pauses only.
- `detected_languages` is empty: the engine is told the language and does not detect one.
- Spike measurements (synthetic macOS voice, one speaker, 8 GB Mac, CPU): peak memory about 2.7 GB,
  level from 10 to 30 minutes of audio; processing time about 0.06-0.085 of the audio length. These say
  the engine runs; accuracy on real classrooms is for the benchmark.

### Speaker Diarization
- Library: pyannote.audio 4.x, pipeline `pyannote/speaker-diarization-community-1` (gated; needs
  `HF_TOKEN`), CPU. Language-agnostic, used on both paths. Uses the pipeline's
  `exclusive_speaker_diarization` (no overlapping turns), which is meant for aligning with ASR.
- Align (`app/pipeline/align.py`): each ASR word takes the speaker turn it overlaps most (nearest
  turn if none). Speaker changes are then snapped to sentence boundaries (. ? ! or a pause), because
  pyannote turn edges are less precise than Whisper's sentences and tend to start a new speaker late:
  a short sentence goes whole to the speaker who finishes it; a long unpunctuated stretch keeps real
  changes but merges one- or two-word flickers into a neighbour. Exception: when a short sentence holds
  a run of at least `ALIGN_MIN_RUN_WORDS` words by a speaker who did not end the previous sentence
  (Whisper merged two speakers with no punctuation between them), it is treated like a long stretch,
  so that speaker keeps their words. Segments are split where the speaker
  changes. Engines without word timestamps give the whole segment the speaker with the most overlap.
  Thresholds: `ALIGN_MIN_RUN_WORDS`, `ALIGN_MIN_RUN_MS`, `ALIGN_PAUSE_MS`, `ALIGN_MAX_SENTENCE_WORDS`
  (starting values from one clip; tune on benchmark data).
- Role labeller (`app/diarization/roles.py`): per anonymous speaker it computes speaking-time
  share, median turn length, loudness relative to the loudest speaker and mean ASR confidence, then
  takes a weighted score. The top score is `teacher`; small, quiet or low-confidence speakers can be
  `background`; the rest are `student`. Default weights use speaking time only, so the default is
  the documented "most speaking time = teacher" rule. Other weights (`ROLE_WEIGHT_*`,
  `BACKGROUND_MAX_*`) are changed only from measured benchmark results.
- No speaker is ever identified as a person. Students stay anonymous `student`.

### Confidence Scoring
- Per-segment confidence from the ASR engine, normalised to 0-1 by the engine (faster-whisper: mean
  word probability; `exp(avg_logprob)` when no words; IndicConformer: mean word probability from the
  CTC frame probabilities)
- Overall confidence: duration-weighted mean of segment confidence (0 for an empty transcript)
- Quality flag: based on overall confidence
- `noisy_segments`: severity from segment confidence (`NOISY_*_BELOW`, untuned starting values)

### Jobs
- One worker runs jobs one at a time, in order (CPU only). More than `MAX_QUEUE` queued jobs → 503.
- Models load in background threads at startup (`PRELOAD`); a submit needing a model that is still
  loading, failed to load, or is not built yet gets 503 `upstream_unavailable` (`retryable: true`).
- Job state: in memory plus one JSON file per job in `JOB_DIR` (container-local, not `/storage`).
  Results are removed 24 h after completion. After a restart, jobs that were running are `failed`
  with `retryable: true`.
- Logs carry job IDs, stages, timings and error codes only: never transcript text or audio paths.

## Error Handling

### If Transcription Fails
1. Status: "failed"
2. Return: Error message to Backend
3. Fallback Options:
   - Teacher re-records audio
   - Teacher manually pastes a transcript (Backend endpoint, no ASR involved)

### If Quality is Poor (<70% confidence)
1. Generate transcript anyway
2. Flag with quality warning
3. Show confidence to teacher
4. Teacher can re-record if unsatisfied
5. Or proceed anyway (the teacher's content review is the final check)

### No Mandatory Review Gate
- Transcript is returned to Backend, which stores it. Generation starts only when the teacher confirms
- Confidence scores shown for information
- Generated materials are still checked by the Review Agent and the teacher

## Technology Stack

- Framework: FastAPI
- Language: Python 3.11+
- ASR: faster-whisper (English); IndicConformer / IndicWhisper / AudioX (Indic)
- Speaker Diarization: pyannote.audio
- Audio Processing: ffmpeg (decode to 16 kHz mono WAV), numpy
- Async: Native FastAPI async/await

## Development Setup

Environment Variables (all in `app/config.py`)
```
STORAGE_PATH=/storage          # where the shared volume is mounted
JOB_DIR=/var/lib/transcription/jobs
HF_TOKEN=...                   # secret, never logged
DEVICE=cpu                     # CPU-only deployment
CPU_THREADS=0                  # 0 = library default
WHISPER_MODEL=large-v3         # default size to be confirmed by the CPU benchmark
INDIC_ENGINE=indic-conformer   # default set by benchmark
INDIC_CONFORMER_DIR=/var/lib/transcription/models/indic-conformer-600m-multilingual
INDIC_CHUNK_MAX_SECONDS=10
DIARIZATION_MODEL=pyannote/speaker-diarization-community-1
PRELOAD=faster-whisper,pyannote  # add indic-conformer to load it at startup instead of on first request
MAX_QUEUE=10
```

Audio Format Support
- MP3, M4A, WAV, OGG, FLAC, WEBM (browser recordings)
- FFmpeg handles conversion
- Maximum 90 minutes. Backend also limits uploads to 200 MB; an undecodable or over-long file ends the job `failed` with `transcription_failed`

Running Tests
```bash
.venv/bin/python -m pytest            # fast suite (fake engines)
.venv/bin/python -m pytest -m slow    # real faster-whisper tiny.en on generated speech
# The IndicConformer slow test runs only when the model files are present:
INDIC_CONFORMER_DIR=<folder> .venv/bin/python -m pytest -m slow tests/engines/test_indic_conformer.py
```

## Deployment

Docker: `transcription-service/Dockerfile` (python:3.11-slim + ffmpeg, CPU-only torch wheels). Not built or run yet.

What compose needs (Member A owns `docker-compose.yml`, which does not have this service yet; this is the request, not the file):
- shared volume mounted at `/storage`, read-only for this service
- a container-local volume for `JOB_DIR` and one for the model cache (Hugging Face downloads), plus one
  for `/var/lib/transcription/models` (IndicConformer, about 2.4 GB) so it is not downloaded on every start
- `HF_TOKEN` from `.env`; optional `WHISPER_MODEL`, `INDIC_ENGINE`, `PRELOAD`, `MAX_QUEUE`
- port 8002 on the internal network only, never published

## For Audio Engineers / ML Team

Phase 1
- [x] FastAPI scaffold (all four endpoints, problem+json, 400 not 422, job store and runner)
- [x] Benchmark scripts (`benchmarks/`: WER, role accuracy, real-time factor, peak memory)
- [ ] Benchmark ASR engines (needs role-played recordings; nothing measured for the report yet)
- [x] Set up faster-whisper (English), CPU int8
- [x] Common engine interface (`app/engines/base.py`)
- [x] IndicConformer behind it (CPU, VAD chunks of at most 10 s)
- [ ] IndicWhisper and AudioX-South (not built: requests for them return 503)
- [x] Audio file handling (ffmpeg decode, 90-minute limit)

Phase 2
- [x] Speaker diarization (pyannote 4.x, run locally on CPU)
- [x] Align and role labeller (default weights = most speaking time)
- [x] Confidence score extraction
- [x] Metadata generation
- [x] Quality flagging logic
- [x] Error handling

Phase 3+
- [ ] Re-benchmark on real classroom recordings
- [ ] Optimize for classroom noise
- [ ] Handle code-switching
- [ ] Caching/optimization

## Integration with Backend

Backend submits
```
POST /api/v1/transcribe
{
  "lecture_id": "lec_<id>",
  "audio_path": "/storage/lectures/usr_<id>/lec_<id>.m4a",
  "model": "english",
  "language": "en",
  "speaker_detection": true
}
```

Transcription Service returns `{job_id, lecture_id, status: "queued"}`. Backend polls status, then fetches `/result`:
```
{
  "job_id": "transcribe_job_...",
  "lecture_id": "lec_<id>",
  "transcription": { ... },
  "metadata": { ... }
}
```

Backend then
1. Stores transcript in PostgreSQL
2. Shows the transcript to the teacher, who may edit it
3. On the teacher's "Generate materials", passes it to the AI Service and shows progress via SSE

<div align="center">

## API Reference

Interactive docs: http://localhost:8002/docs (Swagger, when the service is run locally)

System context: See `ARCHITECTURE.md`

</div>
