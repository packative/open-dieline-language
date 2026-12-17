#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python -m pytest -q test_bench.py
python bench.py "$out/comparison.csv"
diff -u comparison.csv "$out/comparison.csv"
python score.py > "$out/reference"
cat "$out/reference"
grep -q "7820.*3780.*14700.*29080" "$out/reference"
python score.py first.jsonl retry.jsonl > "$out/pilot.csv"
diff -u pilot.csv "$out/pilot.csv"
python overrides.py overrides.jsonl > "$out/params"
cat "$out/params"
grep -qx "passes 98 of 100" "$out/params"
python diagnostic.py
