#!/usr/bin/env bash
# Install the pinned toolchains mojo2verus needs (see TOOLCHAIN.md), then `source env.sh` to use them.
#
#   scripts/setup.sh [--toolchain DIR] [--skip-python] [--skip-verus]
#   scripts/setup.sh --translate-only
#
#   --toolchain DIR   where Verus (with its Z3) goes (default: .toolchain in the repository; or $MOJO2VERUS_TOOLCHAIN)
#   --skip-python     leave .venv alone (mojo2verus and Mojo, from uv.lock)
#   --skip-verus      do not install Verus, Z3 and Rust
#   --translate-only  only what `mojo2verus translate` needs: .venv with mojo2verus, but no Mojo, Verus or Z3
#
# Needs: git, curl, unzip, rustup and a C toolchain (cc). Installs uv if it is missing.
# Runs on x86-64 Linux and Apple silicon macOS. The Verus download is about 450 MB.
set -euo pipefail

VERUS_VERSION="0.2026.10.26.d17fbd0"    # the release zip includes Z3
VERUS_RUST="1.99.1"                     # the Rust version this release was built with

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLCHAIN="${MOJO2VERUS_TOOLCHAIN:-$ROOT/.toolchain}"
SKIP_PYTHON=0
SKIP_VERUS=0
TRANSLATE_ONLY=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --toolchain) TOOLCHAIN="$2"; shift 2 ;;
        --skip-python) SKIP_PYTHON=1; shift ;;
        --skip-verus) SKIP_VERUS=1; shift ;;
        --translate-only) TRANSLATE_ONLY=1; SKIP_VERUS=1; shift ;;
        -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
done

step() { printf '\n==> %s\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "error: '$1' is required" >&2; exit 1; }; }
case "$(uname -sm)" in
    "Linux x86_64")
        VERUS_PLATFORM=x86-linux
        VERUS_SHA256=361674d05f0c1b2c9c3f4d5bc56a8fb2ab9241ed0cceca27780668c292bb4940 ;;
    "Darwin arm64")
        VERUS_PLATFORM=arm64-macos
        VERUS_SHA256=5e62be446a5da782d64caeee41bb1490c8aa3c65c0afe380d1c1dcbe207571ff ;;
    *)  if [[ "$SKIP_VERUS" == 0 ]]; then
            echo "Full setup requires x86-64 Linux or Apple silicon macOS. For translation only, use --translate-only." >&2
            exit 2
        fi ;;
esac
need git
if [[ "$SKIP_VERUS" == 0 ]]; then
    need unzip
    need rustup
fi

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

    step "Rust $VERUS_RUST"
    rustup toolchain install "$VERUS_RUST" --profile minimal

    step "Verus $VERUS_VERSION"
    DIST="$TOOLCHAIN/verus-release"
    if ! grep -qsF "\"$VERUS_VERSION\"" "$DIST/version.json"; then
        TMP="$(mktemp -d "$TOOLCHAIN/download.XXXXXX")"
        trap 'rm -rf "$TMP"' EXIT
        curl -fL --retry 3 -o "$TMP/verus.zip" \
            "https://github.com/verus-lang/verus/releases/download/release/$VERUS_VERSION/verus-$VERUS_VERSION-$VERUS_PLATFORM.zip"
        if command -v sha256sum >/dev/null 2>&1; then SHA256=(sha256sum); else SHA256=(shasum -a 256); fi
        echo "$VERUS_SHA256  $TMP/verus.zip" | "${SHA256[@]}" -c -
        unzip -q "$TMP/verus.zip" -d "$TMP"
        rm -rf "$DIST"
        mv "$TMP/verus-$VERUS_PLATFORM" "$DIST"
    fi
    "$DIST/verus" --version
    "$DIST/z3" --version
fi

step "done"
echo "Now run:  source env.sh"
echo "    then: uv run mojo2verus check tests/pass/sum_to.mojo --diff"
