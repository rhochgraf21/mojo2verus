# Source this file to put the pinned toolchains on PATH (`scripts/setup.sh` installs them; see TOOLCHAIN.md).
# Each variable can be set beforehand to use a toolchain installed elsewhere.
_m2v_root="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
_m2v_tc="${MOJO2VERUS_TOOLCHAIN:-$_m2v_root/.toolchain}"
export VERUS="${VERUS:-$_m2v_tc/verus-release/verus}"
export VERUS_Z3_PATH="${VERUS_Z3_PATH:-$_m2v_tc/verus-release/z3}"
export MOJO="${MOJO:-$_m2v_root/.venv/bin/mojo}"
export PATH="$_m2v_root/.venv/bin:$PATH"
export PYTHONPATH="$_m2v_root/src${PYTHONPATH:+:$PYTHONPATH}"
unset _m2v_root _m2v_tc
