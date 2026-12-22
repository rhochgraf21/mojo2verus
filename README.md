# mojo2verus

A tool for verifying Mojo programs. It translates annotated Mojo to Rust and verifies the result with [Verus](https://github.com/verus-lang/verus). 

mojo2verus has the following goals:

- Bring Verus's proof style to Mojo. Analagous to Verus/Rust, developers can prove properties about mojo programs by writing mojo!

- Complement [MojoProof](https://robertboy18.github.io/MojoProof/index.html). MojoProof proves properties of compiled GPU kernels in Lean by examining the resulting IR output. mojo2verus focuses on source-level verification of mojo code, e.g. data structures, memory management, error handling, concurrent tasks.

- Match Mojo's behavior. Mojo has no formal specification, so mojo2verus relies on [a model of its behavior](docs/semantics-facts.md). We check that model by running differential testing between Mojo programs and their Rust translation.

mojo2verus is a research prototype targeting Mojo 1.2.0.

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

## Install

You need a C compiler, [uv](https://docs.astral.sh/uv/) and [rustup](https://rustup.rs/).

Clone the repo and run:

```bash
scripts/setup.sh   # Mojo 1.2.0, Rust, Verus (see TOOLCHAIN.md)
source env.sh
uv run mojo2verus check tests/pass/sum_to.mojo --diff  # test run
```

To translate without verifying, you don't need Mojo or Verus:

```bash
scripts/setup.sh --translate-only
uv run mojo2verus translate FILE
```

## Supported Mojo

- signed & unsigned integers
- strings and collections (List, Dict, Set, etc.)
- alegbraic data types (structs, tuples, traits)
- polymorphism, generics 
- closures
- non-local control flow, exceptions
- allocation, pointers, shared ownership
- SIMD
- async/await (raising async functions unsupported)

Floats and much of the stdlib (`time`, `os`, `pathlib`, etc.) will translate and run, but proofs do not make assumptions about them.

Inline MLIR, C FFI, Python interop, GPU code, float16 and bfloat16 are rejected.

## Docs

[docs/COVERAGE.md](docs/COVERAGE.md) lists support by feature and stdlib package. 

[docs/VALIDATION.md](docs/VALIDATION.md) states how and which mojo semantics are modeled in Rust.

[docs/PROOFS.md](docs/PROOFS.md) is a guide to writing proofs.

## Tests

```bash
uv run tests/run_tests.py
```

## References

This project is built on Verus:

- Andrea Lattuada, Travis Hance, Chanhee Cho, Matthias Brun, Isitha Subasinghe, Yi Zhou, Jon Howell, Bryan Parno, and Chris Hawblitzel. [Verus: Verifying Rust Programs using Linear Ghost Types](https://doi.org/10.1145/3586037). *Proceedings of the ACM on Programming Languages* 7 (OOPSLA1), 2023.
- Andrea Lattuada, Travis Hance, Jay Bosamiya, Matthias Brun, Chanhee Cho, Hayley LeBlanc, Pranav Srinivasan, Reto Achermann, Tej Chajed, Chris Hawblitzel, Jon Howell, Jacob R. Lorch, Oded Padon, and Bryan Parno. [Verus: A Practical Foundation for Systems Verification](https://doi.org/10.1145/3694715.3695952). *SOSP*, 2024.

And the [Mojo](https://github.com/modular/modular) programming language by Modular.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
