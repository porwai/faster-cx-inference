#!/bin/bash
# Rerun the final benchmark: stock and tuned, held-out conversations, 1, 8 and 32 users, 3 repeats, then the accuracy check.
# Needs: a Modal account (`modal setup`), python3 and uv. It rents L40S GPUs and prints the estimated cost of every run.
#   evidence/reproduce.sh          full benchmark
#   evidence/reproduce.sh quick    tuning subset, one repeat (a few minutes per config)
set -euo pipefail
cd "$(dirname "$0")/.."
modal volume ls fas-models Qwen4-35B-A3B-FP8/PINNED_REVISION.json >/dev/null 2>&1 || modal run serve/download.py
python3 data/generate.py
uv run --with aiohttp python3 tests/test_bench.py
uv run --with aiohttp python3 tests/test_gate.py
if [ "${1:-full}" = quick ]; then
  modal run serve/bench_app.py::main --config stock,one-user,many-users --plan tune
else
  modal run serve/bench_app.py::main --config stock,one-user,many-users --plan final --split heldout
  modal run serve/bench_app.py::main --config stock,one-user,many-users --plan quality --split heldout
fi
python3 bench/collect.py
uv run --with matplotlib python3 bench/chart.py || echo "speed.png needs the full benchmark"
