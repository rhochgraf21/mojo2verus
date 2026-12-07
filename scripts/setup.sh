#!/usr/bin/env bash
# Install the pinned toolchains mojo2verus needs (see TOOLCHAIN.md), then `source env.sh` to use them.
#
#   scripts/setup.sh [--toolchain DIR] [--verus-src DIR] [--skip-python] [--skip-verus] [--jobs N]
#
#   --toolchain DIR   where Verus and Z3 go (default: .toolchain in the repository; or $MOJO2VERUS_TOOLCHAIN)
#   --verus-src DIR   build an existing Verus checkout instead of cloning one (it is checked out at the pin)
#   --skip-python     do not create .venv (Mojo 1.2.0 and mojo2verus)
#   --skip-verus      do not build Verus and Z3
#
# Needs: git, curl, python3 >= 3.11, and a C toolchain (cc). Installs uv and rustup if they are missing.
# Building Verus takes a while (about 10-20 minutes) and a few GB of disk.
set -euo pipefail

MOJO_VERSION="1.2.0"
Z3_WHEEL="z3-solver==4.16.0.0"          # ships the z3 4.16.0 binary that this Verus commit expects
VERUS_REPO="https://github.com/verus-lang/verus.git"
VERUS_COMMIT="c1438ab364093b5ca8a9d387696ad17f8491cb91"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLCHAIN="${MOJO2VERUS_TOOLCHAIN:-$ROOT/.toolchain}"
VERUS_SRC=""
SKIP_PYTHON=0
SKIP_VERUS=0
JOBS=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --toolchain) TOOLCHAIN="$2"; shift 2 ;;
        --verus-src) VERUS_SRC="$2"; shift 2 ;;
        --skip-python) SKIP_PYTHON=1; shift ;;
        --skip-verus) SKIP_VERUS=1; shift ;;
        --jobs) JOBS="$2"; shift 2 ;;
        -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
done

step() { printf '\n==> %s\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "error: '$1' is required" >&2; exit 1; }; }
need git
need curl
need python3
need cc
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "error: python3 >= 3.11 is required" >&2; exit 1; }

if ! command -v uv >/dev/null 2>&1; then
    step "installing uv"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

if [[ $SKIP_PYTHON -eq 0 ]]; then
    step "Python environment (.venv): mojo==$MOJO_VERSION and mojo2verus"
    [[ -d "$ROOT/.venv" ]] || uv venv "$ROOT/.venv"
    uv pip install --python "$ROOT/.venv/bin/python" "mojo==$MOJO_VERSION"
    uv pip install --python "$ROOT/.venv/bin/python" -e "$ROOT"
    "$ROOT/.venv/bin/mojo" --version
fi

if [[ $SKIP_VERUS -eq 0 ]]; then
    mkdir -p "$TOOLCHAIN"
    TOOLCHAIN="$(cd "$TOOLCHAIN" && pwd)"

    if ! command -v rustup >/dev/null 2>&1; then
        step "installing rustup"
        curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none
    fi
    export PATH="$HOME/.cargo/bin:$PATH"

    step "Verus source at $VERUS_COMMIT"
    if [[ -z "$VERUS_SRC" ]]; then
        VERUS_SRC="$TOOLCHAIN/verus"
        [[ -d "$VERUS_SRC/.git" ]] || git clone "$VERUS_REPO" "$VERUS_SRC"
    fi
    VERUS_SRC="$(cd "$VERUS_SRC" && pwd)"
    if [[ "$(git -C "$VERUS_SRC" rev-parse HEAD)" != "$VERUS_COMMIT" ]]; then
        git -C "$VERUS_SRC" fetch origin "$VERUS_COMMIT" 2>/dev/null || git -C "$VERUS_SRC" fetch origin
        git -C "$VERUS_SRC" checkout --detach "$VERUS_COMMIT"
    fi

    step "Rust toolchain (from Verus's rust-toolchain.toml) and cargo-make"
    (cd "$VERUS_SRC" && rustup show active-toolchain || rustup toolchain install)
    command -v cargo-make >/dev/null 2>&1 || cargo install --locked cargo-make

    step "Z3 ($Z3_WHEEL, from PyPI)"
    if [[ ! -x "$VERUS_SRC/source/z3" ]]; then
        [[ -d "$TOOLCHAIN/z3env" ]] || uv venv "$TOOLCHAIN/z3env"
        uv pip install --python "$TOOLCHAIN/z3env/bin/python" "$Z3_WHEEL"
        Z3_BIN="$(find "$TOOLCHAIN/z3env" -type f -name z3 -perm -u+x | head -n 1)"
        [[ -n "$Z3_BIN" ]] || { echo "error: no z3 binary in the $Z3_WHEEL wheel" >&2; exit 1; }
        cp "$Z3_BIN" "$VERUS_SRC/source/z3"
    fi
    "$VERUS_SRC/source/z3" --version

    step "building Verus (cargo make build)"
    # the build installs cargo-verus into ~/.cargo/bin, which runs the `verus` next to itself to build vstd
    mkdir -p "$HOME/.cargo/bin"
    for b in verus rust_verify; do ln -sfn "$VERUS_SRC/source/target-verus/release/$b" "$HOME/.cargo/bin/$b"; done
    (cd "$VERUS_SRC/source" && VERUS_Z3_PATH="$VERUS_SRC/source/z3" env ${JOBS:+CARGO_BUILD_JOBS="$JOBS"} cargo make build)

    step "assembling $TOOLCHAIN/verus-dist"
    DIST="$TOOLCHAIN/verus-dist"
    mkdir -p "$DIST"
    cp "$VERUS_SRC/source/target-verus/release/verus" "$VERUS_SRC/source/target-verus/release/rust_verify" "$DIST/"
    for f in libverus_builtin.rlib libverus_builtin_macros.so libverus_state_machines_macros.so libvstd.rlib vstd.vir; do
        cp "$VERUS_SRC/source/target-verus/debug/$f" "$DIST/"
    done
    [[ "$VERUS_SRC" == "$TOOLCHAIN/verus" ]] || ln -sfn "$VERUS_SRC" "$TOOLCHAIN/verus"
    "$DIST/verus" --version | head -n 3
fi

step "done"
echo "Now run:  source env.sh"
echo "    then: python -m mojo2verus check tests/pass/sum_to.mojo --diff"
