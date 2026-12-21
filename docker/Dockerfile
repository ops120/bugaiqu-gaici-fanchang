# syntax=docker/dockerfile:1
# Song of Theseus CN Docker image
# Targets CUDA 12.1 / PyTorch 2.4.0 (compatible with driver CUDA 12.2, e.g. driver 535).

FROM node:22-bookworm-slim AS frontend-build
ARG NPM_REGISTRY=https://registry.npmmirror.com
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --registry=${NPM_REGISTRY}
COPY frontend/ ./
RUN npm run build

FROM debian:bookworm-slim AS plus-source
ARG PLUS_SOURCE_REVISION=baa409c2e7e5e775f09b4e92a220808f4827d2cc
ARG PLUS_REPO_URL=https://github.com/ASLP-lab/YingMusic-Singer-Plus.git
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && git init /upstream \
    && git -C /upstream remote add origin "${PLUS_REPO_URL}" \
    && git -C /upstream fetch --depth=1 origin "${PLUS_SOURCE_REVISION}" \
    && git -C /upstream checkout --detach FETCH_HEAD

FROM python:3.11-slim-bookworm

ARG DEBIAN_FRONTEND=noninteractive
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
ARG TORCH_VERSION=2.4.0
ARG TORCHVISION_VERSION=0.19.0
ARG TORCHAUDIO_VERSION=2.4.0
ARG VCS_REF=unknown

LABEL org.opencontainers.image.title="Song of Theseus CN" \
      org.opencontainers.image.description="Chinese lyric rewrite local workbench (Song of Theseus fork)" \
      org.opencontainers.image.licenses="AGPL-3.0-only" \
      org.opencontainers.image.revision="${VCS_REF}"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_INDEX_URL=${PIP_INDEX_URL} \
    YINGSTUDIO_HOST=0.0.0.0 \
    YINGSTUDIO_PORT=23253 \
    YINGSTUDIO_DATA_ROOT=/data/song-data \
    YINGSTUDIO_MODEL_ROOT=/data/models \
    YINGMUSIC_PLUS_ROOT=/opt/YingMusic-Singer-Plus \
    HF_HOME=/data/models/huggingface \
    HF_HUB_CACHE=/data/models/huggingface/hub \
    HF_HUB_DISABLE_TELEMETRY=1 \
    TORCH_HOME=/data/models/torch \
    PYTHONPATH=/app:/opt/YingMusic-Singer-Plus

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        build-essential \
        curl \
        espeak-ng \
        ffmpeg \
        libespeak-ng1 \
        libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# PyTorch 2.4.0 + CUDA 12.1 wheels from PyPI (via domestic mirror)
# Constraints prevent the inference dependencies from upgrading torch/numpy.
COPY docker/requirements.txt /tmp/requirements-docker-cn.txt
RUN printf 'numpy==2.1.2\ntorch==%s\ntorchvision==%s\ntorchaudio==%s\n' \
        "${TORCH_VERSION}" "${TORCHVISION_VERSION}" "${TORCHAUDIO_VERSION}" > /tmp/constraints.txt \
    && python -m pip install --no-cache-dir --upgrade pip setuptools wheel \
    && python -m pip install --no-cache-dir \
        "numpy==2.1.2" \
        "torch==${TORCH_VERSION}" "torchvision==${TORCHVISION_VERSION}" "torchaudio==${TORCHAUDIO_VERSION}" \
    && python -m pip install --no-cache-dir -r /tmp/requirements-docker-cn.txt -c /tmp/constraints.txt

COPY . /app
COPY --from=frontend-build /build/dist /app/frontend/dist
COPY --from=plus-source /upstream/src /opt/YingMusic-Singer-Plus/src
COPY --from=plus-source /upstream/LICENSE /opt/YingMusic-Singer-Plus/LICENSE
COPY --from=plus-source /upstream/LICENSE-STABILITY /opt/YingMusic-Singer-Plus/LICENSE-STABILITY
COPY --from=plus-source /upstream/README.md /opt/YingMusic-Singer-Plus/README.md

RUN mkdir -p /data/models /data/song-data /data/sessions /data/singers \
    && python -c "import torch, torchaudio; print('PyTorch', torch.__version__, 'CUDA', torch.version.cuda, 'torchaudio', torchaudio.__version__)" \
    && python -c "from src.YingMusicSinger.infer.YingMusicSinger import YingMusicSinger; print('YingMusic-Singer-Plus inference imports ready')"

# Must run from YingMusic root because its inference code uses ./src/... relative paths.
WORKDIR /opt/YingMusic-Singer-Plus
VOLUME ["/data"]
EXPOSE 23253
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD curl --fail --silent http://127.0.0.1:23253/api/health || exit 1

CMD ["python", "/app/app.py"]
