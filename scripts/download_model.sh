#!/usr/bin/env bash
# Download the free QVAC VisionPsy2-850M GGUF pair (Apache-2.0, ~578 MB total)
# from the official qvac Hugging Face repo. No account or API key needed.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models
base="https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main"
for f in VisionPsy2-850M-q4_k_m-imat.gguf mmproj-VisionPsy2-850M-q8.gguf; do
  if [ -s "models/$f" ]; then echo "already have models/$f"; continue; fi
  echo "downloading $f ..."
  curl -L --fail -o "models/$f" "$base/$f"
done
ls -lh models/
