# mojo2verus

Verify Mojo programs with [Verus](https://github.com/verus-lang/verus), a formal verifier for Rust, by transpiling annotated Mojo source into Verus-checked Rust. Targets **Mojo 1.2.0**.

```mojo
@spec
def triangle(n: Int) -> Int:
    return n * (n - 1) // 2


@requires(0 <= n and n <= 1000)
@ensures(result == triangle(n))
def sum_to(n: Int) -> Int:
    var s = 0
    var i = 0
    while i < n:
        invariant(0 <= i and i <= n)
        invariant(s == triangle(i))
        invariant(s <= 1000 * i)
        decreases(n - i)
        prove(triangle(i + 1) == triangle(i) + i, by=nonlinear)
        s += i
        i += 1
    return s
```

```
$ mojo2verus check sum_to.mojo --diff
differential: output matches mojo run (1 lines)
verified: sum_to.mojo
```

Specs use Mojo syntax, and `mojo2verus build` removes them before it builds the program. Overflow, bounds and termination are checked too.

## Install

Install from a clone of this repository. `pip install` is not supported yet.

x86-64 Linux or Apple silicon macOS, a C compiler and [rustup](https://rustup.rs/). Python and its packages are managed with [uv](https://docs.astral.sh/uv/).

```bash
scripts/setup.sh   # Mojo, Rust, Z3 and Verus, pinned (see TOOLCHAIN.md)
source env.sh
uv run mojo2verus check tests/pass/sum_to.mojo --diff
```

To translate without verifying (no Mojo or Verus needed): `scripts/setup.sh --translate-only`, then `uv run mojo2verus translate FILE`.

## Specs

| | |
|---|---|
| `@requires`, `@ensures` (`result`, `old(x)`), `@decreases` | contracts |
| `invariant(e)`, `decreases(e)` | first statements of a loop |
| `@spec`, `@proof`, `use_lemma(f(x))` | spec functions and lemmas |
| `prove(e)`, `prove(e, by=nonlinear)` | proof steps |
| `forall(Int, lambda i: ...)`, `exists`, `implies` | logic |

More on writing proofs: [docs/PROOFS.md](docs/PROOFS.md).

## Scope

Verified:
- Int8-Int64, UInt8-UInt64. Overflows are flagged unless marked @wrapping.
- Strings and string methods.
- List, Dict, Set, Optional, Variant, tuples.
- Structs, traits, generics, closures, match.
- raises, try/except/finally, with.
- Integer SIMD, vectorize.
- alloc, Pointer, ArcPointer, OwnedPointer.
- async/await (not raising async functions).
- TaskGroup. Tasks can't write the same data.

Opaque to proofs (translated and run): floats, os, time, random, pathlib, rest of the stdlib.

Not supported: inline MLIR, C FFI, Python interop, GPU code, float16 and bfloat16.

What is covered, per feature and stdlib package: [docs/COVERAGE.md](docs/COVERAGE.md). What "verified" guarantees and what it rests on: [docs/VALIDATION.md](docs/VALIDATION.md).

## Tests

```bash
uv run tests/run_tests.py
```

## About

A research prototype. Apache-2.0 (`LICENSE`, `NOTICE`).

## References

mojo2verus is built on Verus:

- Andrea Lattuada, Travis Hance, Chanhee Cho, Matthias Brun, Isitha Subasinghe, Yi Zhou, Jon Howell, Bryan Parno, and Chris Hawblitzel. [Verus: Verifying Rust Programs using Linear Ghost Types](https://doi.org/10.1145/3586037). *Proceedings of the ACM on Programming Languages* 7 (OOPSLA1), 2023.
- Andrea Lattuada, Travis Hance, Jay Bosamiya, Matthias Brun, Chanhee Cho, Hayley LeBlanc, Pranav Srinivasan, Reto Achermann, Tej Chajed, Chris Hawblitzel, Jon Howell, Jacob R. Lorch, Oded Padon, and Bryan Parno. [Verus: A Practical Foundation for Systems Verification](https://doi.org/10.1145/3694715.3695952). *SOSP*, 2024.
