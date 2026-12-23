#!/usr/bin/env bash
# D-140 registered local replication: frozen v2.1 compiler + verifier and direct answers, four open-weight models.
set -u
cd "$(dirname "$0")/../.."
PY=.venv/Scripts/python.exe
for M in qwen3:8b qwen3.5:4b phi4-mini llama3.2:3b; do
  T=$(echo "$M" | tr ':.' '-_' )
  $PY experiments/v2/run_v2_compiler.py --stage R7 --splits transfer heldout --repeats 2 --max-calls 36 --model ollama:$M --prompt COMPILER_V2_1 > experiments/v2/log_r7_compile_$T.txt 2>&1
  $PY experiments/transfer/run_transfer.py --systems qa --max-calls 97 --workers 1 --model ollama:$M > experiments/v2/log_r7_transfer_direct_$T.txt 2>&1
  $PY experiments/v2/r6_heldout_direct.py --model ollama:$M --max-calls 88 > experiments/v2/log_r7_heldout_direct_$T.txt 2>&1
done
echo R7 DONE
