FROM python:3.12-slim

# ffmpeg decodes every accepted format (mp3, m4a, wav, ogg, flac, webm).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
# torch with its CUDA libraries is about 3 GB, so it gets its own layer that a requirements change does not rebuild.
# English Whisper, speaker labels and the Whisper-based Indic engines use the graphics card when compose gives one;
# IndicConformer runs on the CPU.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch==2.15.0 torchaudio==2.11.1 --index-url https://download.pytorch.org/whl/cu134
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt

# CTranslate2 loads the CUDA 12 cuBLAS and cuDNN from the pip packages above, beside torch's CUDA 13 ones.
ENV LD_LIBRARY_PATH=/usr/local/lib/python3.12/site-packages/nvidia/cublas/lib:/usr/local/lib/python3.12/site-packages/nvidia/cudnn/lib

COPY app ./app

# Job snapshots live here (container-local, never the shared /storage volume).
ENV JOB_DIR=/var/lib/transcription/jobs
# IndicConformer files (about 2.4 GB) are downloaded here on first load; mount a volume to keep them.
RUN mkdir -p /var/lib/transcription/jobs /var/lib/transcription/models

# Internal only: compose must not publish this port.
EXPOSE 8002
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
