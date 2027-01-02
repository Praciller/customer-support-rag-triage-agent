#!/bin/sh
# Regenerate the hash-locked dependency files after editing requirements*.txt.
# Pass --upgrade to move every pin to the newest allowed version.
set -eu
cd "$(dirname "$0")/.."

# Resolved for Python 3.12 on every platform: CI uses Linux and Windows.
export UV_CUSTOM_COMPILE_COMMAND="sh scripts/lock-deps.sh"
lock() {
    uv pip compile --quiet --universal --python-version 3.12 --generate-hashes "$@"
}

lock requirements.production.txt --output-file requirements.production.lock "$@"
# The dev lock is a superset that reuses the production pins and CPU-only Torch.
lock requirements.txt --constraint requirements.production.lock \
    --torch-backend cpu --output-file requirements.dev.lock "$@"
