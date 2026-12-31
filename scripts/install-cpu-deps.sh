#!/bin/sh
set -eu

# The production lock comes first, so CI runs the exact packages Docker installs.
python -m pip install --require-hashes -r requirements.production.lock
# Adds test tools and optional local embeddings on CPU-only Torch.
python -m pip install --require-hashes -r requirements.dev.lock \
    --extra-index-url https://download.pytorch.org/whl/cpu
python -m pip check
