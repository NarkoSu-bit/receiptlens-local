#!/usr/bin/env bash
# Build llama.cpp (pinned release b11938, the version Tether's VisionPsy2
# scripts pin) CPU-only, just the multimodal CLI. Free and offline after clone.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -d vendor/llama.cpp ]; then
  git clone --depth 1 --branch b11938 https://github.com/ggml-org/llama.cpp vendor/llama.cpp
fi
mkdir -p .tmpbuild
export TMPDIR="$PWD/.tmpbuild"  # some VMs have a tiny tmpfs /tmp; keep compiler temp on disk
cmake -S vendor/llama.cpp -B vendor/llama.cpp/build \
  -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF
cmake --build vendor/llama.cpp/build --target llama-mtmd-cli -j 2
echo "built: vendor/llama.cpp/build/bin/llama-mtmd-cli"
echo "export LLAMA_MTMD_CLI=\$PWD/vendor/llama.cpp/build/bin/llama-mtmd-cli"
