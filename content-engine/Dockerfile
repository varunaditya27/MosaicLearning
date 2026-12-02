# syntax=docker/dockerfile:1.7

ARG PYTHON_IMAGE=python:3.12-slim-trixie

# Kokoro voice model, pinned by checksum. Its own stage and layer, so code changes never re-download it.
FROM scratch AS models
ADD --chmod=0444 --checksum=sha256:beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a \
    https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx /models/kokoro-v1.0.onnx
ADD --chmod=0444 --checksum=sha256:bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d \
    https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin /models/voices-v1.0.bin

# ffmpeg, built from the official source tarball with only what the pipeline uses (concat, mp3 encoding, loudness,
# JPEG). About 8 MB, where Debian's ffmpeg package and its codecs are about 430 MB.
FROM ${PYTHON_IMAGE} AS ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libmp3lame-dev nasm pkg-config xz-utils \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:7138d28c96d9d3e3af4ee3d8cad72741f8ffb40da90c1112235dea3ecd3178a3 \
    https://ffmpeg.org/releases/ffmpeg-8.1.3.tar.xz /src/ffmpeg.tar.xz
RUN cd /src && tar xf ffmpeg.tar.xz && cd ffmpeg-8.1.3 \
    && ./configure --prefix=/opt/ffmpeg --disable-everything --disable-autodetect --disable-doc --disable-debug \
        --disable-network --disable-ffplay --enable-small --enable-ffmpeg --enable-ffprobe --enable-libmp3lame \
        --enable-protocol=file,pipe --enable-bsfs \
        --enable-demuxer=mov,wav,mp3,concat,image2 --enable-muxer=mp4,mp3,image2,mjpeg,null \
        --enable-decoder=h264,pcm_s16le,mp3,mp3float,mjpeg --enable-encoder=libmp3lame,mjpeg,pcm_s16le \
        --enable-parser=h264,mpegaudio,mjpeg \
        --enable-filter=aresample,apad,loudnorm,volumedetect,aformat,anull,null,scale,format,atrim,asetpts \
    && make -j"$(nproc)" && make install && strip /opt/ffmpeg/bin/ffmpeg /opt/ffmpeg/bin/ffprobe

# LaTeX for equations: the official TeX Live installer with only the packages a formula needs (about 150 MB,
# where Debian's texlive packages are about 530 MB).
FROM ${PYTHON_IMAGE} AS texlive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl perl xz-utils \
    && rm -rf /var/lib/apt/lists/*
RUN cd /tmp && curl -fsSL https://mirror.ctan.org/systems/texlive/tlnet/install-tl-unx.tar.gz | tar xz \
    && cd install-tl-* \
    && TEXLIVE_INSTALL_NO_CONTEXT_CACHE=1 TEXLIVE_INSTALL_NO_DISKCHECK=1 ./install-tl \
        --scheme=infraonly --no-doc-install --no-src-install --paper=a4 --no-interaction --texdir=/opt/texlive \
    && /opt/texlive/bin/*/tlmgr install latex-bin latex cm amsmath amsfonts standalone preview babel babel-english \
        hyphen-english dvisvgm \
    && ln -s "$(ls /opt/texlive/bin)" /opt/texlive/bin/current \
    && rm -rf /opt/texlive/tlpkg /tmp/install-tl-*

# Build stage: the compiler and headers needed to build pycairo and manimpango stay here, out of the final image.
FROM ${PYTHON_IMAGE} AS builder
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
RUN rm -f /etc/apt/apt.conf.d/docker-clean \
    && echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        build-essential libcairo2-dev libpango1.0-dev pkg-config
RUN python -m venv /opt/venv
# The lock pins every package with hashes, so the image installs exactly what was tested.
COPY requirements.lock /tmp/requirements.lock
RUN --mount=type=cache,target=/root/.cache/pip \
    /opt/venv/bin/pip install --require-hashes --no-deps -r /tmp/requirements.lock
# Test suites bundled inside numpy, scipy and others are never used at runtime.
RUN find /opt/venv/lib -type d \( -name tests -o -name test \) -path '*/site-packages/*' -prune -exec rm -rf {} +

# Runtime stage: only what rendering needs.
FROM ${PYTHON_IMAGE} AS runtime
RUN rm -f /etc/apt/apt.conf.d/docker-clean \
    && echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        fonts-noto-core libcairo2 libharfbuzz-subset0 libmp3lame0 libpango-1.0-0 libpangocairo-1.0-0 libpangoft2-1.0-0 tini

# A fixed user id, so files written to a mounted folder have a predictable owner.
RUN groupadd --gid 1000 runner \
    && useradd --uid 1000 --gid 1000 --create-home --shell /usr/sbin/nologin runner

ENV PATH="/opt/venv/bin:/opt/texlive/bin/current:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/home/runner

COPY --from=ffmpeg /opt/ffmpeg/bin/ffmpeg /opt/ffmpeg/bin/ffprobe /usr/local/bin/
COPY --from=texlive /opt/texlive /opt/texlive
COPY --from=builder /opt/venv /opt/venv
COPY --from=models /models /app/models
WORKDIR /app
# Most frequently changed, so last.
COPY app ./app
RUN mkdir -p /app/data /app/exports /app/lectures /app/jobs /storage \
    && chown runner:runner /app/data /app/exports /app/lectures /app/jobs /storage \
    && chmod 700 /app/lectures /storage

USER runner
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"]
# tini is PID 1: it forwards stop signals and reaps the ffmpeg and manim child processes.
# One worker: jobs live in this process's memory.
ENTRYPOINT ["tini", "--"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
