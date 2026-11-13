FROM python:3.12-slim

# ffmpeg decodes every accepted format (mp3, m4a, wav, ogg, flac, webm).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
# CPU-only deployment: take torch from the CPU wheel index to avoid pulling CUDA libraries.
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt

COPY app ./app

# Job snapshots live here (container-local, never the shared /storage volume).
ENV JOB_DIR=/var/lib/transcription/jobs
# IndicConformer files (about 2.4 GB) are downloaded here on first load; mount a volume to keep them.
RUN mkdir -p /var/lib/transcription/jobs /var/lib/transcription/models

# Internal only: compose must not publish this port.
EXPOSE 8002
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
