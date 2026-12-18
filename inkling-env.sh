#!/usr/bin/env bash
set -euo pipefail

export UV_CACHE_DIR=/opt/optimist-uv-cache UV_NO_CACHE=0
export UV_CONSTRAINT=/opt/optimist-deploy/inkling-constraints.txt
wheel='https://wheels.vllm.ai/f89471b21e5f18efc4b79a8b25d14979a1b7cebe/vllm-0.34.1rc1.dev43%2Bgf89471b21-cp38-abi3-manylinux_2_28_x86_64.whl'
exec uv tool run --python 3.12 --torch-backend cu132 --with transformers==5.23.0 --from "vllm @ ${wheel}" \
    python -c 'from importlib.metadata import version
expected = {"vllm": "0.34.1rc1.dev43+gf89471b21", "torch": "2.14.0+cu132", "transformers": "5.23.0"}
installed = {name: version(name) for name in expected}
assert installed == expected, installed
print(installed)'
