# Pinned toolchains

`scripts/setup.sh` installs all of these (see its `--help`); `source env.sh` puts them on PATH.

| Tool | Version | How installed |
|---|---|---|
| Mojo | 1.2.0 (2016d0cd) | `uv sync --group mojo` (pinned in `uv.lock`) |
| mblack (the Mojo parser) | 26.7.0, the version Mojo 1.2.0 depends on | `uv sync` (pinned in `uv.lock`) |
| Verus | 0.2026.10.26.d17fbd0 | prebuilt release from GitHub |
| Rust (for Verus) | 1.99.1 | `rustup toolchain install 1.99.1` |
| Z3 | 4.16.0 | included in the Verus release |

Targets: `x86_64-unknown-linux-gnu` and `aarch64-apple-darwin` (64-bit `Int`).
