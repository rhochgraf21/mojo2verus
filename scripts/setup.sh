#!/usr/bin/env bash
# Install the pinned toolchains mojo2verus needs (see TOOLCHAIN.md), then `source env.sh` to use them.
#
#   scripts/setup.sh [--toolchain DIR] [--verus-src DIR] [--skip-python] [--skip-verus] [--jobs N]
#   scripts/setup.sh --translate-only
#
#   --toolchain DIR   where Verus and Z3 go (default: .toolchain in the repository; or $MOJO2VERUS_TOOLCHAIN)
#   --verus-src DIR   build an existing Verus checkout instead of cloning one (it is checked out at the pin)
#   --skip-python     leave .venv alone (mojo2verus and Mojo, from uv.lock)
#   --skip-verus      do not build Verus and Z3
#   --translate-only  only what `mojo2verus translate` needs: .venv with mojo2verus, but no Mojo, Verus or Z3
#
# Needs: git, curl and a C toolchain (cc). Installs uv and rustup if they are missing.
# Runs on x86-64 Linux and Apple silicon macOS. Building Verus takes a while (up to 20 minutes) and a few GB of disk.
set -euo pipefail

Z3_WHEEL="z3-solver==4.16.0.0"          # ships the z3 4.16.0 binary that this Verus commit expects
VERUS_REPO="https://github.com/verus-lang/verus.git"
VERUS_COMMIT="c1438ab364093b5ca8a9d387696ad17f8491cb91"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLCHAIN="${MOJO2VERUS_TOOLCHAIN:-$ROOT/.toolchain}"
VERUS_SRC=""
SKIP_PYTHON=0
SKIP_VERUS=0
TRANSLATE_ONLY=0
JOBS=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --toolchain) TOOLCHAIN="$2"; shift 2 ;;
        --verus-src) VERUS_SRC="$2"; shift 2 ;;
        --skip-python) SKIP_PYTHON=1; shift ;;
        --skip-verus) SKIP_VERUS=1; shift ;;
        --translate-only) TRANSLATE_ONLY=1; SKIP_VERUS=1; shift ;;
        --jobs) JOBS="$2"; shift 2 ;;
        -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
done

step() { printf '\n==> %s\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "error: '$1' is required" >&2; exit 1; }; }
case "$(uname -sm)" in
    "Linux x86_64") DYLIB=so ;;
    "Darwin arm64") DYLIB=dylib ;;
    *)  if [[ "$SKIP_VERUS" == 0 ]]; then
            echo "Full setup requires x86-64 Linux or Apple silicon macOS. For translation only, use --translate-only." >&2
            exit 2
        fi ;;
esac
need git

step "Mojo standard library source for import resolution"
STDLIB="$ROOT/third_party/modular-stdlib"
if [[ ! -d "$STDLIB" ]]; then
    git clone --depth 1 --branch mojo/v1.2.0 --filter=blob:none --sparse https://github.com/modular/modular "$STDLIB"
fi
if [[ "$(git -C "$STDLIB" rev-parse HEAD)" != 527d069ee11a41ac5320af1f9402db0a66b2b868 ]]; then
    echo "Expected modular tag mojo/v1.2.0 in $STDLIB. Check the existing checkout." >&2
    exit 1
fi
if [[ ! -f "$STDLIB/Mojo/stdlib/std/__init__.mojo" ]]; then
    git -C "$STDLIB" sparse-checkout add Mojo/stdlib
fi
need curl
[[ "$TRANSLATE_ONLY" == 1 ]] || need cc
if ! command -v uv >/dev/null 2>&1; then
    step "installing uv"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

if [[ $SKIP_PYTHON -eq 0 ]]; then
    step "Python environment (.venv)"
    if [[ $TRANSLATE_ONLY -eq 1 ]]; then
        uv sync --locked --project "$ROOT"
    else
        uv sync --locked --project "$ROOT" --group mojo
        "$ROOT/.venv/bin/mojo" --version
    fi
fi
if [[ $TRANSLATE_ONLY -eq 1 ]]; then
    echo "Now run: uv run mojo2verus translate tests/pass/sum_to.mojo"
    exit 0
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

    # cargo-verus looks for verus next to itself. Keep what the build installs out of the user's bin directory.
    export CARGO_INSTALL_ROOT="$TOOLCHAIN/cargo-install"
    export PATH="$CARGO_INSTALL_ROOT/bin:$PATH"
    mkdir -p "$CARGO_INSTALL_ROOT/bin"

    step "Rust toolchain (from Verus's rust-toolchain.toml) and cargo-make"
    # (in the Verus directory, whose rust-toolchain.toml selects the version: there may be no default one)
    (cd "$VERUS_SRC" && rustup toolchain install)
    command -v cargo-make >/dev/null 2>&1 || (cd "$VERUS_SRC" && cargo install --locked cargo-make)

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
    for b in verus rust_verify; do ln -sfn "$VERUS_SRC/source/target-verus/release/$b" "$CARGO_INSTALL_ROOT/bin/$b"; done
    (cd "$VERUS_SRC/source" && VERUS_Z3_PATH="$VERUS_SRC/source/z3" env ${JOBS:+CARGO_BUILD_JOBS="$JOBS"} cargo make build)

    step "assembling $TOOLCHAIN/verus-dist"
    DIST="$TOOLCHAIN/verus-dist"
    mkdir -p "$DIST"
    cp "$VERUS_SRC/source/target-verus/release/verus" "$VERUS_SRC/source/target-verus/release/rust_verify" "$DIST/"
    for f in libverus_builtin.rlib "libverus_builtin_macros.$DYLIB" "libverus_state_machines_macros.$DYLIB" libvstd.rlib vstd.vir; do
        cp "$VERUS_SRC/source/target-verus/debug/$f" "$DIST/"
    done
    [[ "$VERUS_SRC" == "$TOOLCHAIN/verus" ]] || ln -sfn "$VERUS_SRC" "$TOOLCHAIN/verus"
    "$DIST/verus" --version | head -n 3
fi

step "done"
echo "Now run:  source env.sh"
echo "    then: uv run mojo2verus check tests/pass/sum_to.mojo --diff"
