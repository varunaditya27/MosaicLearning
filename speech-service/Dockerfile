FROM python:3.12-slim

# git fetches parler-tts at its pinned commit; libsndfile reads and writes the WAV files.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
# torch with its CUDA libraries is about 3 GB, so it gets its own layer. This pair is the matching one measured on the
# development card (RTX 5050); torch 2.15 has no torchaudio build that matches it on every index.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128 --extra-index-url https://pypi.org/simple
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
# descript-audiotools, which Parler needs, asks for protobuf below 5, but the tokenizer cannot load with it (measured:
# ImportError on google.protobuf.runtime_version). Version 7 works with both, so it goes in after the resolver is done.
RUN --mount=type=cache,target=/root/.cache/pip pip install --no-deps "protobuf==7.36.2"

COPY app ./app

# The model (3.6 GB) downloads here on first use; compose keeps this folder in a volume. numba, which librosa uses,
# needs a writable place for its cache, and the root filesystem is read-only.
ENV HF_HOME=/models NUMBA_CACHE_DIR=/tmp/numba
RUN useradd --create-home --uid 1000 runner && mkdir -p /models && chown runner:runner /models
USER runner

# Internal only: compose must not publish this port.
EXPOSE 8003
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
