#!/bin/bash
# Launch benchmark runs from a private copy of the code, so later edits cannot disturb an upload. Exits non-zero if any run failed.
#   serve/run.sh CONFIGS PLAN SPLIT [TAG]
set -uo pipefail
cd "$(dirname "$0")/.."; root=$PWD; snap=$(mktemp -d); trap 'rm -rf "$snap"' EXIT
cp -R bench data serve "$snap/"; mkdir -p "$snap/evidence"; ln -s "$root/evidence/raw" "$snap/evidence/raw"; ln -s "$root/evidence/spend.md" "$snap/evidence/spend.md"
log=$(mktemp -t fas-run); (cd "$snap" && modal run serve/bench_app.py::main --config "$1" --plan "$2" --split "$3" --tag "${4:-}") >"$log" 2>&1; rc=$?
grep -E "^(SAVED|ERROR)|\"users\"" "$log" | cut -c1-330
if [ $rc -ne 0 ] || ! grep -q '^SAVED' "$log" || grep -qE '^SAVED.*FAILED|^ERROR' "$log"; then echo "RUN FAILED (rc $rc), log $log"; tail -15 "$log" | cut -c1-400; exit 1; fi
