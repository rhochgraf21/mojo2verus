# Coverage

This page lists the parts of Mojo 1.2.0 and its standard library that mojo2verus supports.

## Support levels

- Verified: runs like Mojo, and proofs can reason about it.
- Heap specs: verified, but your specs must describe the memory, for example that a pointer is live (live(p)) or initialized (init(p, k)).
- Opaque: runs like Mojo, but proofs know nothing about the result, or only a count.
- Run-only: runs like Mojo, but mojo2verus rejects it.

See [VALIDATION.md](VALIDATION.md) for more information on how language features are validated.

## Language features

| Feature | Status |
|---|---|
| **Types** | |
| `Int`, `Int8` to `Int64`, `UInt8` to `UInt64`, 128-bit integers | Verified |
| Integer overflow | An error, or wraps with `@wrapping` or `check --wrapping` |
| Integer casts | Verified, with Mojo's wrapping |
| `Bool` | Verified |
| Floats and float math | Opaque |
| `float16`, `bfloat16` | Not supported |
| Tuples, including ordering | Verified |
| `Optional`, `Variant` | Verified |
| **Control flow** | |
| `if`, `while`, `while ... else`, `break`, `continue`, recursion, `:=` | Verified |
| `for` over ranges, lists, arrays and user iterators | Verified |
| `for ... else` over `range` and other register-passable iterators | Not supported with Mojo 1.2 |
| `match` on `Int`, `Bool`, `Optional` and struct patterns, with guards | Verified |
| `**` on run-time values | Not yet supported |
| **Functions** | |
| `imm`, `mut`, `var`, `out` and `ref` arguments | Verified |
| Default, keyword-only and positional-only arguments | Verified |
| Overloads, static methods, `@implicit` conversions | Verified |
| Closures with capture lists, lambdas, calls through function values | Verified |
| Function-valued arguments with specs (`f.requires(x)`, `f(x)`) | Verified |
| Heterogeneous variadic packs | Not yet supported |
| **Errors** | |
| Typed and untyped `raises`, `raise`, `try`/`except`/`else`/`finally` | Verified |
| `with`, on normal, early `return` and error paths | Verified |
| **Structs, traits and generics** | |
| Custom and overloaded `__init__`, copy and move initializers, `__eq__` | Verified |
| `@wf` invariants | Verified |
| Destructors, at Mojo's destruction points | Verified |
| Values with a destructor last used inside `try`, `with` or `match` | Not yet supported |
| Values with a destructor held in a `List`, `Optional`, tuple or pointer | Not yet supported |
| Required and default trait methods, inherited specs | Verified |
| Generic functions and structs (monomorphized), associated trait members | Verified |
| `comptime if`, `comptime for`, `comptime assert` | Verified |
| **Collections and strings** | |
| `List`, with slices, comprehensions and `sort` | Verified |
| `Span`, `Array` | Verified |
| `Span.reverse()` | Not supported with Mojo 1.2 |
| `Dict`, `Set`, in Mojo's insertion order | Verified |
| `Dict` and `Set` keyed by structs with float or `String` fields or a custom `__eq__` | Run-only |
| Strings as UTF-8 bytes: `+`, comparison, `in`, `find`, `rfind`, `startswith`, `endswith`, `strip`, `split`, `replace`, `join`, `count`, case methods, byte slices, codepoint counts | Verified |
| `splitlines`, `codepoints` | Opaque |
| **SIMD** | |
| Integer and `Bool` lanes: arithmetic, masks, `select`, reductions, shuffles, `vectorize` | Verified |
| Float vectors wider than one lane, in proofs | Not yet supported |
| **Memory** | |
| `alloc`, `dealloc`, `Pointer` offsets, reads and writes | Verified. Out-of-bounds accesses, uninitialized reads and use after free are proof obligations or rejected |
| `ArcPointer`, `OwnedPointer` | Verified |
| Recursive `ArcPointer` and `OwnedPointer` types | Not supported with Mojo 1.2 |
| Untracked pointers: leaked allocations, pointers stored in structs or returned, origin-erased pointers, bitcast views, `String.unsafe_ptr` | Heap specs |
| **Concurrency** | |
| `async`, `await`, `create_task`, `TaskGroup` as fork-join | Verified. Tasks must be joined and must not race |
| `async` functions that raise | Not supported with Mojo 1.2 |
| `std.atomic` used directly | Not yet supported. Use the `m2v` atomics |
| **Ghost state** | |
| Linear ghost tokens (`@ghost` structs) | Verified |
| `PCell`, `PPtr`, `PAtomic*`, `AtomicInvariant` from `m2v` (`src/mojo2verus/mojo_lib/`) | Verified |
| **Other** | |
| Python interop, C FFI (`external_call`), inline MLIR, GPU code | Not supported |

91% of the code samples in the Mojo language reference and manual translate (524 of 572).

## Standard library

The Mojo 1.2.0 standard library has 2,533 public APIs.

| Status | APIs |
|---|---|
| Verified | 369 |
| Opaque | 1,128 |
| Not supported | 1,036 |

These are opaque:

- `os`, `time`, `random`, `tempfile` and `pathlib`
- functions and types known only by their signature, such as `Counter`, `Deque`, `LinkedList`, `BitSet`, `Interval` and `Path`
- functions whose body is more than a single `return`, such as `gcd`, `lcm`, `ceildiv` and `align_up`
- `bin`, `oct`, `hex`, `chr`, `bit_reverse`, `byte_swap` and rotations

`check --diff` can't run some opaque functions, such as those in `os` and `time`. It compares the output up to the first such call.

By package:

| Package | APIs | Verified | Opaque | Not supported |
|---|---|---|---|---|
| `algorithm` | 16 | 1 | 5 | 10 |
| `atomic` | 26 | 0 | 0 | 26 |
| `base64` | 4 | 0 | 3 | 1 |
| `benchmark` | 78 | 1 | 58 | 19 |
| `bit` | 15 | 13 | 2 | 0 |
| `builtin` | 407 | 46 | 215 | 146 |
| `collections` | 651 | 126 | 311 | 214 |
| `compile` | 6 | 0 | 4 | 2 |
| `complex` | 25 | 0 | 19 | 6 |
| `documentation` | 1 | 0 | 0 | 1 |
| `ffi` | 57 | 0 | 25 | 32 |
| `format` | 11 | 3 | 3 | 5 |
| `hash` | 9 | 2 | 1 | 6 |
| `io` | 30 | 1 | 18 | 11 |
| `iter` | 22 | 4 | 7 | 11 |
| `itertools` | 8 | 1 | 6 | 1 |
| `logger` | 21 | 0 | 19 | 2 |
| `math` | 96 | 16 | 66 | 14 |
| `memory` | 182 | 20 | 27 | 135 |
| `origin` | 18 | 0 | 0 | 18 |
| `os` | 63 | 3 | 44 | 16 |
| `pathlib` | 28 | 0 | 23 | 5 |
| `pwd` | 4 | 0 | 3 | 1 |
| `python` | 131 | 0 | 31 | 100 |
| `random` | 18 | 0 | 16 | 2 |
| `reflection` | 32 | 0 | 11 | 21 |
| `runtime` | 2 | 0 | 2 | 0 |
| `simd` | 153 | 84 | 28 | 41 |
| `stat` | 15 | 0 | 7 | 8 |
| `subprocess` | 1 | 0 | 1 | 0 |
| `sys` | 128 | 28 | 74 | 26 |
| `tempfile` | 17 | 0 | 14 | 3 |
| `testing` | 52 | 12 | 22 | 18 |
| `time` | 6 | 0 | 6 | 0 |
| `traits` | 13 | 0 | 5 | 8 |
| `utils` | 187 | 8 | 52 | 127 |

## Generating the full tables

The tables with one row per API and per documentation section aren't checked in. To generate them, first fetch the stdlib source. It is licensed under Apache 2.0 with LLVM exceptions.

```bash
git clone --depth 1 --branch mojo/v1.2.0 --filter=blob:none --sparse https://github.com/modular/modular \
    third_party/modular-stdlib && git -C third_party/modular-stdlib sparse-checkout set Mojo/stdlib
```

Then:

```bash
python tools/api_evidence.py       # docs/api_evidence.json: the stdlib APIs the checked programs use
python tools/api_probe.py          # docs/api_probes.json: a probe program per remaining API
python tools/stdlib_inventory.py   # docs/STDLIB-COVERAGE.md: one row per API
python tools/syntax_inventory.py   # docs/SYNTAX-COVERAGE.md: one row per documentation section
```
