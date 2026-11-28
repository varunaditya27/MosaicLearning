FROM python:3.12-slim-trixie

# PYTHONPATH: the offline ingestion scripts in /data/ingestion import app.*.
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/models PYTHONPATH=/srv
WORKDIR /srv
# torch is about 3 GB with its CUDA libraries, so it gets its own layer that a requirements change does not rebuild.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cu134
COPY requirements.txt requirements-dev.txt ./
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements-dev.txt

RUN groupadd --gid 1000 runner && useradd --uid 1000 --gid 1000 --create-home --shell /usr/sbin/nologin runner \
    && mkdir -p /models && chown runner:runner /models
COPY pytest.ini ./
COPY app ./app
COPY tests ./tests

USER runner
EXPOSE 8001
# One worker: the embedding model is loaded once into this process (about 1.2 GB on the graphics card).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
