#!/usr/bin/env bash
# Rebuild results from fixed inputs. Run after scripts/setup.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
source env.sh
case "${1:---full}" in
    --smoke|--full) ;;
    *) echo 'usage: scripts/validate.sh [--smoke|--full]' >&2; exit 2 ;;
esac
for tool in "$MOJO" "$VERUS" "$VERUS_Z3_PATH"; do
    if [[ ! -x "$tool" ]]; then
        echo "Missing executable $tool. Run scripts/setup.sh first." >&2
        exit 1
    fi
done
export PYTHONHASHSEED=0
export PYTHONUNBUFFERED=1
mkdir -p out/qa
log=$(mktemp -d out/qa/run.XXXXXXXX)
echo "Logs in $log"
failed=()
# A failing step is recorded, and the steps after it still run.
run() {
    local name=$1
    shift
    echo "Running $*"
    if ! "$@" 2>&1 | tee "$log/$name.log"; then
        failed+=("$name")
    fi
}
finish() {
    if [[ ${#failed[@]} -gt 0 ]]; then
        echo "Failed steps: ${failed[*]}. See the logs in $log." >&2
        exit 1
    fi
}
{
    git rev-parse HEAD
    git status --short
    uv run --no-sync python --version
    "$MOJO" --version
    "$VERUS" --version
    "$VERUS_Z3_PATH" --version
} | tee "$log/versions.log"
run docs uv run --no-sync tests/check_docs.py --verify
run smoke uv run --no-sync tests/run_tests.py pass/sum_to.mojo fail/overflow.mojo pass/variant_payloads.mojo
finish  # nothing below is worth running if these fail
[[ "${1:-}" == --smoke ]] && exit 0

run tests uv run --no-sync tests/run_tests.py
# Port differences are reported separately from tool failures.
rm -f out/verus_port_results.json
run ports uv run --no-sync tests/run_verus_port.py -j 3 --report-only
[[ ! -f out/verus_port_results.json ]] || cp out/verus_port_results.json "$log/"
run specs uv run --no-sync tests/qa/spec_check.py -j 2 --samples 30
run vacuity uv run --no-sync tests/qa/vacuity.py -j 4 --ports
run mutation uv run --no-sync tests/qa/mutate.py -j 4 --max 8
run conformance uv run --no-sync tests/qa/conformance.py -j 4 -n 20 --seed 0
run oracle uv run --no-sync tests/qa/prove_fuzz.py -j 4 0 700
run fuzz uv run --no-sync tests/qa/fuzz.py -j 4 0 8520
echo "Review skips, unmatched ports, unchecked clauses and surviving mutants in $log."
finish
