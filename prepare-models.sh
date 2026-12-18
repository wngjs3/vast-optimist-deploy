#!/usr/bin/env bash
set -euo pipefail

model_root=${OPTIMIST_MODEL_ROOT:-/models}
export HF_HOME="$model_root/hf"
cd /opt/Optimist
launcher=(.venv/bin/python -m scripts.release.launch)
"${launcher[@]}" --revision 6670ff0ff292b6f6ed653d32a97a7099605aa971 \
    --cache-dir "$model_root/assets" --prepare-only
.venv/bin/hf download thinkingmachines/Inkling-2-Mini \
    --revision 7a67ae2314b44ef05c87fd1d4d311c58aaeb18f6 \
    --cache-dir "$model_root/assets/inkling"
python3.12 /opt/optimist-deploy/cache_bundle.py seal "$model_root"
