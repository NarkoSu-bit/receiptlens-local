#!/usr/bin/env bash
# Run ReceiptLens on all three example receipts with the real local model
# and save full results (raw answer + extraction + validation) to results/.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${LLAMA_MTMD_CLI:=$PWD/vendor/llama.cpp/build/bin/llama-mtmd-cli}"
export LLAMA_MTMD_CLI
for name in receipt_clear receipt_blurry receipt_discount; do
  echo "=== $name ==="
  python3 -m receiptlens.cli analyze "examples/$name.png" \
    --out "results/$name.result.json" --csv results/expenses.csv
done
echo "done: results/*.result.json + results/expenses.csv"
