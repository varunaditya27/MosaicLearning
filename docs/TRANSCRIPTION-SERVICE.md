<div align="center">

# TRANSCRIPTION SERVICE

**Speech-to-Text • Speaker Detection • Quality Scoring**

</div>


## Overview

The Transcription Service converts teacher classroom lectures into structured transcripts. 
It reads the audio Backend saved on the shared volume, runs ASR and speaker diarization, scores
confidence and flags quality, enabling the teacher-assisted learning path.

---

## Purpose

**Who uses it?** Backend API (internal)  
**What it does?** Audio → Transcript with timestamps, speakers, confidence  
**Why separate?** Resource-intensive; scales/fails independently from API  

---

## Architecture

```mermaid
graph LR
    BE["Backend API"]
    TR["Transcription Service<br/>FastAPI"]
    
    ASR["ASR Engines<br/>Whisper / IndicConformer / IndicWhisper"]
    DIAR["Speaker<br/>Diarization"]
    
    FS["Shared Volume<br/>/storage/lectures"]
    
    BE -->|HTTP| TR
    TR -->|Process| ASR
    TR -->|Separate| DIAR
    TR -->|Read audio| FS
```

**Responsibilities:**
- Reads audio from the shared volume (written by Backend)
- ASR model selection (`english` or `indic`, chosen by teacher toggle)
- Speech-to-text conversion
- Speaker diarization (separate speakers)
- Segment-level confidence scores
- Metadata extraction (duration, detected languages)
- Quality flagging (good/fair/poor)
- Error handling and quality gates
- Job state kept on disk/in memory only. **No database access**; Backend stores results

---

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

---

## API Summary

> `contracts/openapi/transcription.yaml` is the authority. This is a map of it. Each job is one
> lecture; there is at most **one active job per `lecture_id`** (a second submission gets 409), and results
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

---

## ASR Models (MVP Research Phase)

### Two Independent Models

**Model 1: English Transcription**
- Purpose: Lectures in English or English-dominant
- Default: `faster-whisper` large-v3 (self-hosted)
- Accuracy and code-switching behaviour: to be verified in the Phase 1 benchmark

**Model 2: Indian Language Transcription**
- Purpose: Lectures in Hindi, Kannada, Telugu, Tamil
- Pluggable engines, all kept available for testing; the Phase 1 benchmark picks the default:
  - AI4Bharat **IndicConformer-600M** multilingual (MIT license, 22 languages)
  - AI4Bharat **IndicWhisper** (Whisper fine-tune; best on most Vistaar benchmarks)
  - Jivi **AudioX-South** (Tamil, Telugu, Kannada, Malayalam)
- Accuracy: measured on the team's own samples (WER, real-time factor, memory, timestamp support)

### Teacher Selection
- No automatic language detection in MVP
- Teacher explicitly selects "English" or "Indian Language" with a toggle in the frontend
- `model: english` implies `language: en`; `model: indic` requires `language` ∈ hi, kn, te, ta
- `engine` values for the Indic path: `indic-conformer`, `indic-whisper`, `audiox-south`. The field is a **hidden developer override**; teachers only choose English / Indian Language + the language, and the benchmark-chosen default is used otherwise
- Simple, unambiguous

### Research Tasks (Phase 1)
- [ ] Evaluate faster-whisper large-v3 (English)
- [ ] Evaluate IndicConformer, IndicWhisper, AudioX-South (hi/kn/te/ta)
- [ ] Check whether each Indic engine provides segment/word timestamps
- [ ] Test on sample lectures with accents/noise/code-switching (>=5 per language)
- [ ] Document setup and performance in a benchmark report

---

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
| **segments.text** | Transcribed text for this segment |
| **segments.start_time_ms** | When segment starts (reference audio) |
| **segments.end_time_ms** | When segment ends |
| **segments.speaker** | "teacher", "student", "background" (pyannote returns anonymous speakers; the speaker with the most speaking time is labelled teacher; a heuristic, so treat as a hint) |
| **segments.confidence** | 0-1 score for accuracy |
| **metadata.overall_confidence** | 0-1 average across all segments |
| **metadata.quality_flag** | "good" (>85%), "fair" (70-85%), "poor" (<70%) |
| **metadata.detected_languages** | Languages reported by the engine, informational only (may be empty on some Indic engines); the language used is the one the teacher selected |

---

## Quick Start

### Local Setup
```bash
cd transcription-service

# Install dependencies
pip install -r requirements.txt

# Set environment
export STORAGE_PATH=/storage
export HF_TOKEN=...   # pyannote models are gated on Hugging Face

# Run
uvicorn app.main:app --reload --port 8002
```

### Docker
```bash
docker-compose up transcription-service
# Internal only: compose does not publish port 8002 to the host
```

---

## Processing Details

### Audio Storage
- **Input Path**: `/storage/lectures/{teacher_id}/{lecture_id}.{ext}` (shared volume, written by Backend)
- **Temp Processing**: Service reads from input path
- **Output**: Transcript returned over HTTP; Backend stores it in PostgreSQL

### ASR Processing
```python
from faster_whisper import WhisperModel

model = WhisperModel("large-v3")  # English path
segments, info = model.transcribe(audio_file)

# Indic path: an engine interface with IndicConformer / IndicWhisper / AudioX implementations
```

### Speaker Diarization
```python
# Library: pyannote.audio (language-agnostic, both paths)
# Identifies speaker changes
# Marks segments as "teacher" or "student"
```

### Confidence Scoring
- Per-segment confidence from ASR model
- Overall confidence: average of all segments
- Quality flag: based on overall confidence

---

## Error Handling

### If Transcription Fails
1. **Status**: "failed"
2. **Return**: Error message to Backend
3. **Fallback Options**:
   - Teacher re-records audio
   - Teacher manually pastes a transcript (Backend endpoint, no ASR involved)

### If Quality is Poor (<70% confidence)
1. **Generate transcript anyway**
2. **Flag with quality warning**
3. **Show confidence to teacher**
4. **Teacher can re-record if unsatisfied**
5. **Or proceed anyway (the teacher's content review is the final check)**

### No Mandatory Review Gate
- Transcript is returned to Backend, which stores it. Generation starts only when the teacher confirms
- Confidence scores shown for information
- Generated materials are still checked by the Review Agent and the teacher

---

## Technology Stack

- **Framework**: FastAPI
- **Language**: Python 3.11+
- **ASR**: faster-whisper (English); IndicConformer / IndicWhisper / AudioX (Indic)
- **Speaker Diarization**: pyannote.audio
- **Audio Processing**: librosa, scipy
- **Async**: Native FastAPI async/await

---

## Development Setup

**Environment Variables:**
```
STORAGE_PATH=/storage
HF_TOKEN=...
WHISPER_MODEL=large-v3
INDIC_ENGINE=indic-conformer   # default set by benchmark
```

**Audio Format Support:**
- MP3, M4A, WAV, OGG, FLAC, WEBM (browser recordings)
- FFmpeg handles conversion
- Maximum 90 minutes. Backend also limits uploads to 200 MB; an undecodable or over-long file ends the job `failed` with `transcription_failed`

**Running Tests:**
```bash
pytest

# Test with sample audio
pytest tests/test_transcription.py -k whisper
```

---

## Deployment

**Docker:**
```dockerfile
FROM python:3.11-slim
RUN apt-get install -y ffmpeg
# ... build steps ...
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
```

**Environment** (docker-compose.yml):
```yaml
transcription-service:
  environment:
    STORAGE_PATH: /storage
    WHISPER_MODEL: large-v3
```

---

## For Audio Engineers / ML Team

**Phase 1:**
- [ ] FastAPI scaffold
- [ ] Benchmark ASR engines
- [ ] Set up faster-whisper (English)
- [ ] Set up Indic engines behind a common interface
- [ ] Audio file handling

**Phase 2:**
- [ ] Speaker diarization implementation
- [ ] Confidence score extraction
- [ ] Metadata generation
- [ ] Quality flagging logic
- [ ] Error handling

**Phase 3+:**
- [ ] Re-benchmark on real classroom recordings
- [ ] Optimize for classroom noise
- [ ] Handle code-switching
- [ ] Caching/optimization

---

## Integration with Backend

**Backend submits:**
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

**Transcription Service returns** `{job_id, lecture_id, status: "queued"}`. Backend polls status, then fetches `/result`:
```
{
  "job_id": "transcribe_job_...",
  "lecture_id": "lec_<id>",
  "transcription": { ... },
  "metadata": { ... }
}
```

**Backend then:**
1. Stores transcript in PostgreSQL
2. Shows the transcript to the teacher, who may edit it
3. On the teacher's "Generate materials", passes it to the AI Service and shows progress via SSE

---

<div align="center">

## 📖 API Reference

**Interactive docs:** http://localhost:8002/docs (Swagger, when the service is run locally)

**System context:** See `ARCHITECTURE.md`

</div>
