#!/usr/bin/env bash
set -euo pipefail

model_root=${OPTIMIST_MODEL_ROOT:-/models}
export HF_HOME="$model_root/hf" HF_HUB_OFFLINE=1
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}" PYTHONUNBUFFERED=1
export UV_CACHE_DIR=/opt/optimist-uv-cache UV_NO_CACHE=0
export UV_CONSTRAINT=/opt/optimist-deploy/inkling-constraints.txt

python3.12 /opt/optimist-deploy/cache_bundle.py check "$model_root"
cd /opt/Optimist
exec .venv/bin/python -m scripts.release.launch \
    "$HF_HOME/hub/models--CMU-AIRe--Optimist/snapshots/6670ff0ff292b6f6ed653d32a97a7099605aa971" \
    --cache-dir "$model_root/assets" "$@"
