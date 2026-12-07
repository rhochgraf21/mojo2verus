# Pinned toolchains

`scripts/setup.sh` installs all of these (see its `--help`); `source env.sh` puts them on PATH.

| Tool | Version | How installed |
|---|---|---|
| Mojo | 1.2.0 (2016d0cd) | `uv venv .venv && uv pip install mojo==1.2.0` |
| mblack grammar | modular/modular tag `mojo/v1.2.0` (527d069e) | vendored in `src/mojo2verus/_vendor/mblib2to3` (MIT, see LICENSE.mblack) |
| Verus | verus-lang/verus `c1438ab364093b5ca8a9d387696ad17f8491cb91` | built from source: `cd source && cargo make build` |
| Rust (for Verus) | 1.99.1 | `rustup toolchain install 1.99.1` (from Verus's rust-toolchain.toml) |
| Z3 | 4.16.0 | binary taken from the PyPI wheel `z3-solver==4.16.0.0` |

Target: `x86_64-unknown-linux-gnu` (64-bit `Int`).
