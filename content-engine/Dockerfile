FROM python:3.12-slim-bookworm

# Manim needs cairo/pango to build and LaTeX (+ dvisvgm) for equations; ffmpeg joins the clips.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential pkg-config libcairo2-dev libpango1.0-dev ffmpeg curl \
        texlive-latex-base texlive-latex-extra texlive-fonts-recommended texlive-lang-english dvisvgm \
        fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
RUN useradd --create-home runner && mkdir -p /app/data && chown -R runner /app/data
USER runner

# Kokoro model files are mounted at /app/models (see README); .env is passed with --env-file.
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD curl -fs http://localhost:8000/api/v1/health || exit 1
# One worker: jobs live in this process's memory.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
