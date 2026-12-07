#!/usr/bin/env bash
# Translator coverage per corpus: which parts of src/mojo2verus the regression tests, the Verus ports and the
# fuzzer's programs exercise. Translation only (no Mojo or Verus), a few minutes. Needs `coverage` in .venv
# (`.venv/bin/python -m pip install coverage`). Reports go to out/qa/coverage/<group>.txt and .json, and
# tests/qa/coverage_map.py summarizes them per translator function.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=out/qa/coverage
mkdir -p "$OUT"
for g in tests ports fuzz; do
    .venv/bin/python -m coverage run --branch --source=src/mojo2verus --data-file="$OUT/.cov_$g" \
        tests/qa/cov_translate.py "$g" "${FUZZ_COUNT:-500}"
    .venv/bin/python -m coverage report --data-file="$OUT/.cov_$g" > "$OUT/$g.txt"
    .venv/bin/python -m coverage json --data-file="$OUT/.cov_$g" -o "$OUT/$g.json" -q
done
.venv/bin/python -m coverage combine --keep --data-file="$OUT/.cov_all" "$OUT"/.cov_tests "$OUT"/.cov_ports "$OUT"/.cov_fuzz
.venv/bin/python -m coverage report --data-file="$OUT/.cov_all" > "$OUT/all.txt"
.venv/bin/python -m coverage json --data-file="$OUT/.cov_all" -o "$OUT/all.json" -q
.venv/bin/python tests/qa/coverage_map.py "$OUT"
