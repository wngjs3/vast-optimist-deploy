FROM ghcr.io/astral-sh/uv:0.13.17@sha256:8a8ced7a249d54afdfd379333702f195b60da67fed5c8889770fb02202ac6919 AS uv
FROM vastai/base-image:cuda-13.2.1-auto@sha256:a1dad2ae3bfb0bf78a79a58e7b1db9e9170298a030fc25a4ae0af2a94a3d846b

COPY --from=uv /uv /uvx /usr/local/bin/
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git git-lfs ffmpeg libgl1 build-essential python3.12 \
    && rm -rf /var/lib/apt/lists/*

ENV GIT_LFS_SKIP_SMUDGE=1 UV_CACHE_DIR=/opt/optimist-uv-cache UV_NO_CACHE=0
WORKDIR /opt/Optimist
RUN git init -q && git remote add origin https://github.com/MaxSobolMark/Optimist.git \
    && git fetch --depth=1 origin 2cb8a0e5218f596976bb534ec1f05a34437a6fd2 \
    && git checkout --detach FETCH_HEAD \
    && UV_NO_CACHE=1 uv sync --locked --python /usr/bin/python3.12 --no-dev --extra gpu --extra maxdiffusion --extra webapp \
    && JAX_PLATFORMS=cpu .venv/bin/python -m scripts.release.launch --help

COPY inkling-constraints.txt inkling-env.sh run.sh register-vast.sh prepare-models.sh cache_bundle.py /opt/optimist-deploy/
RUN bash /opt/optimist-deploy/inkling-env.sh
