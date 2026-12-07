# What is covered

mojo2verus targets **Mojo 1.2.0**. Every construct and stdlib API falls into one of the support levels below.
Anything the translator cannot handle is rejected with a message; it is never silently mistranslated.

## Support levels

| Level | Meaning | Examples |
|---|---|---|
| verified | translates, runs like Mojo, and proofs reason about it | integers, Bool, String, List/Dict/Set/Optional/Variant, structs, traits, generics, closures, typed errors, integer SIMD, safe pointers, ArcPointer, tasks, destructors, calls through function values, `sort`, tuple ordering |
| verified with heap specs | untracked pointers, verified against a ghost heap; specs say `live(p)`, `start(p)`, `cells(p)`, `init(p, k)`, `p[unsafe_offset=k]`, `@modifies(p)` | leaked allocations, pointers stored in structs or returned, origin-erased pointers, bitcast views, `String.unsafe_ptr` |
| run-only | translates and runs like Mojo; a program using it never verifies | Dict/Set keyed by structs with float or String fields or a custom `__eq__` |
| opaque | translates; proofs assume nothing about results (a `mut self` method may change the receiver arbitrarily) | floats and float math, os/time/random/tempfile/pathlib, stdlib functions and types known only by signature (Counter, Deque, LinkedList, BitSet, Interval, Path, ...) |
| exact, opaque to proofs | runs exactly like Mojo; proofs know nothing (or only a count) about the result | stdlib bodies that are not a single `return` (`gcd`, `lcm`, `ceildiv`, `align_up`), `splitlines`, `codepoints`, `bin`/`oct`/`hex`/`chr`, `bit_reverse`, `byte_swap`, rotations |

What "verified" guarantees, and what it rests on, is in [VALIDATION.md](VALIDATION.md).

## Language

Verified:
- **Integers:** `Int`, `Int8`-`Int64`, `UInt8`-`UInt64`, 128-bit, casts with Mojo's wrapping semantics. Overflow
  is an error by default; `@wrapping` or `check --wrapping` gives Mojo's own wrapping semantics instead.
- **Control flow:** `if`, `while`, `for` over ranges, lists, arrays and user iterators, `break`/`continue`,
  `while ... else`, recursion, `match` (Int, Bool, Optional, struct patterns, guards), walrus `:=`.
- **Functions:** `imm`/`mut`/`var`/`out`/`ref` arguments, overloads, default, keyword-only and positional-only
  arguments, static methods, `@implicit` conversions.
- **Errors:** `raises` (typed and untyped), `raise`, `try`/`except`/`else`/`finally`, `with` (normal, early
  `return` and error paths).
- **Structs and traits:** custom and overloaded `__init__`, copy and move initializers, `__eq__`, `@wf`
  invariants, destructors at Mojo's destruction points, required and default trait methods, inherited specs.
- **Compile-time parameters:** generic functions and structs (monomorphized), `comptime if`/`for`/`assert`,
  associated trait members.
- **Closures:** nested `def`s with capture lists, lambdas, function-valued arguments with specs
  (`f.requires(x)`, `f(x)`).
- **Collections:** `List` (slices, comprehensions), `Span`, `Array`, `Dict` and `Set` in Mojo's insertion order,
  `Optional`, `Variant`, tuples.
- **Strings:** a verified UTF-8 byte model: `+`, comparison, `find`/`rfind`, `in`, `startswith`/`endswith`,
  `strip`/`split`/`replace`/`join`/`count`, case methods, byte slices, codepoint counts.
- **SIMD:** integer and Bool lanes: arithmetic, masks, `select`, reductions, shuffles, `vectorize`.
- **Memory:** `alloc`/`dealloc`, `Pointer` offsets, reads and writes, `ArcPointer`, `OwnedPointer`.
  Out-of-bounds accesses, uninitialized reads and use after free are proof obligations or rejected.
- **Concurrency:** `async`/`await`, `create_task`, `TaskGroup` as fork-join. The translator enforces race freedom
  and joining.
- **Ghost state:** linear ghost tokens (`@ghost` structs), permissioned cells, pointers and atomics
  (`from m2v import PCell, PPtr, PAtomic*, AtomicInvariant`, in `mojo_lib/`).

Rejected with a message:
- **Out of scope:** float16/bfloat16, Python interop, C FFI (`external_call`), inline MLIR, GPU code.
- **Mojo 1.2 behavior the translator will not rely on:** `for ... else` over `range` and other register-passable
  iterators (Mojo can skip the `else`), `Span.reverse()` (Mojo misorders some lengths), recursive
  `OwnedPointer`/`ArcPointer` types and raising `async` functions (Mojo cannot build them).
- **Not yet:** float SIMD vectors wider than one lane in proofs, `**` on run-time values, heterogeneous variadic
  packs, `std.atomic` used directly (use the m2v forms), a value with a destructor last used inside `try`, `with`
  or `match`, or held in a List, Optional, tuple or pointer.

**Measured on the Mojo documentation:** of the 572 complete code samples in the Mojo language reference and manual,
524 translate (91%). The 48 that do not use Python interop, C FFI, inline MLIR, float16/bfloat16 SIMD, or
`for ... in range ... else`.

## Standard library

Of the 2,533 public APIs of the Mojo 1.2.0 standard library:

| Status | APIs | Meaning |
|---|---|---|
| precise | 369 | modeled with a specification and used by a checked test program; proofs reason about it |
| translates | 1,128 | accepted as run-only or opaque: proofs assume nothing about its result |
| missing | 1,036 | rejected by the translator today |

"Translates" is 9 run-only, 58 opaque and 4 modeled-but-untested APIs that the test programs use, 520 that a
generated probe program shows to translate, and 537 whose signature the opaque layer accepts.

| Package | APIs | precise | translates | missing |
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

## The per-API and per-sample tables

The full tables are generated, not shipped. To build them, fetch the stdlib source (Apache 2.0 with LLVM
exceptions; only `Mojo/stdlib`):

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
