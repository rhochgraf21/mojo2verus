# Porting Verus's test suite to Mojo

Goal: every test case in Verus's own suite that has a faithful Mojo counterpart gets a Mojo port, and
mojo2verus must reach **the same verdict** as Verus does on the original (verifies / fails with the same
number of verification errors / is rejected). Cases with no Mojo counterpart are recorded with a reason.

Sources:
- `verus-lang/verus/source/rust_verify_test/tests/<file>.rs` — 4711 `#[test]` cases
- `verus-lang/verus/examples/**/*.rs` — example programs (verify as a whole)

## Layout and headers

One Mojo file per ported case: `tests/verus_port/<verus file stem>/<test name>.mojo`
(examples: `tests/verus_port/examples/<path with / replaced by __>.mojo`).

```mojo
# verus-test: integers.rs::test1_fails
# verus-expect: fail 1
```

| Verus expectation | header |
|---|---|
| `=> Ok(())` | `# verus-expect: ok` |
| `assert_one_fails(err)` | `# verus-expect: fail 1` |
| `assert_fails(err, n)` | `# verus-expect: fail n` |
| other verification failures (`assert_any_vir_error` excluded) | `# verus-expect: fail` |
| `assert_vir_error_msg`, `assert_rust_error_msg`, type/mode errors (rejected before verification) | `# verus-expect: reject` |

Optional: `# check-flags: --wrapping`.

Run: `source env.sh && .venv/bin/python tests/run_verus_port.py -j 2 <filter>`
(results also in `out/verus_port_results.json`). Single file with full output:
`.venv/bin/python -m mojo2verus check <file> --out /tmp/x --verus-arg=--verify-root`.

## What "faithful" means

- Same logical content: the same functions, preconditions, postconditions, loop invariants, asserts, the
  same intentional failure (the line marked `// FAILS` must be the one that fails in the port).
- Exec Rust becomes executable Mojo; `spec fn` becomes `@spec def`; `proof fn` becomes `@proof def`.
- Do not strengthen or weaken specs to make a port pass. If the port cannot reach Verus's verdict because
  mojo2verus lacks something, **keep the faithful port** (it will show as a mismatch) and report the gap.
- If a case has no Mojo counterpart at all (Verus-only feature: modes/tracked/ghost types, state
  machines, lifetimes, `&mut` prophecy features, Rust traits machinery, macros, atomics, invariants,
  attribute syntax tests, …), do not port it; list it in the manifest with a reason.
- Mojo must accept the erased program (`mojo build` runs first): use Mojo 1.2 syntax (see below).

## Verus → Mojo spec DSL (see docs/PROOFS.md and tests/pass/*.mojo for examples)

| Verus | Mojo port |
|---|---|
| `spec fn f(x: int) -> int { e }` | `@spec` `def f(x: int) -> int: return e` (body: return / if-return trees / `var x = e`) |
| `proof fn lemma(x: int) requires P ensures Q { ... }` | `@proof` `@requires(P)` `@ensures(Q)` `def lemma(x: int): ...` (body: `prove(...)`, `use_lemma(...)`, if/else) |
| `fn f(x: u32) -> (r: u32) requires P ensures Q` | `@requires(P)` `@ensures(Q)` `def f(x: UInt32) -> UInt32:` (`result` names the return value) |
| `int`, `nat`, `u8..u128`, `i8..i128`, `usize`/`isize` | `int`, `nat`, `UInt8..UInt128`, `Int8..Int128`; `usize` → `UInt` (64-bit), `isize` → `Int` |
| `assert(e)` | `prove(e)` (or Mojo `assert e`, which is checked at run time too) |
| `assert(e) by(nonlinear_arith) requires A` | `prove(e, by=nonlinear, requires=(A,))` |
| `assert(e) by(bit_vector)` | `prove(e, by=bit_vector)` |
| `assert(e) by { lemma(x); }` | `prove(e, by=lemma(x))` |
| `assume(e)` | `assume(e)` |
| `lemma(x);` (call in proof/exec) | `use_lemma(lemma(x))` |
| `forall\|i: int\| P` | `forall(Int, lambda i: P)` (`int` binder) |
| `exists\|i: int\| P` | `exists(Int, lambda i: P)` |
| `#[trigger] e` | `trigger(e)` |
| `a ==> b`, `a <==> b` | `implies(a, b)`, `iff(a, b)` |
| `old(x)` for `&mut` param | `old(x)` for a `mut` argument |
| `while c invariant I decreases D { }` | `while c:` with leading `invariant(I)` / `decreases(D)` statements |
| `decreases e` on a fn | `@decreases(e)` |
| `#[verifier::opaque]` / `reveal(f)` | `@opaque` / `reveal(f)` |
| `recommends P` | `@recommends(P)` (spec fns) |
| `x as int`, `x as u8` | in specs ints are mathematical already; `UInt8(e)` is a wrapping (truncating) cast |
| `Vec<T>`, `v@`, `v.len()`, `v[i]`, `v.push(x)` | `List[T]`, (spec view implicit) `len(v)`, `v[i]`, `v.append(x)` |
| `Seq<T>` params of spec fns | `List[T]` parameters of `@spec` functions are `Seq` views |
| structs / enums | `@fieldwise_init struct`; enums → `Variant[...]` or a struct with a tag |
| `match` on ints/bool/Option | `match` statement |
| `Option<T>` | `Optional[T]` (`.value()` requires `is not None`) |
| overflow obligations on `+` | same (strict mode); `@wrapping` for wrapping code |

Mojo 1.2 syntax reminders: `def` only (no `fn`); `var x = e` declarations (no implicit declaration);
argument conventions `mut x: T`, `var x: T`, plain = immutable; `x^` moves; integer `//` and `%` floor,
`/` truncates; `List` is not implicitly copyable (`.copy()`); `print(...)`; no `len()` of String.

## Manifest

Each port batch writes `tests/verus_port/<stem>/MANIFEST.md`: one line per Verus case:
`| case | ported / not portable | reason or notes | verdict match |`.

## Results

Coverage of Verus's suite (`rust_verify_test/tests`, 4711 `#[test]` cases in 146 files, plus `examples/`):

- Files with Mojo-expressible content were triaged case by case, each with a `MANIFEST.md`. Every case
  is listed, as either ported or not portable with a reason.
- The remaining files test Verus/Rust machinery with no Mojo counterpart, so they were not ported:
  - state machines, modes and tracked/ghost types
  - lifetimes, `&mut` prophecy and reborrows
  - attribute syntax, external specifications and broadcast groups
  - atomics, invariants, `dyn` traits and modules

**Final run (after round 3 of fixes):** 1103 ported cases (Verus unit tests plus examples). Of these:
- **878** reach Verus's verdict
- **96** are known differences, 23 of them `integer_ring` (not comparable)
- **129** are other mismatches (translator gaps)

That is an **81.3%** match rate over the comparable ports (878 of 1080).

**After Phase 5a–5c** (Strings and String keys, Spans, linear ghost tokens and `m2v` cells; 66 new acceptance
ports): 1169 ported cases, **969** reach Verus's verdict, **106** known differences (23 not comparable), **94**
other mismatches: **84.6%** over the comparable ports (969 of 1146). No port that matched before regressed.

**After Phase 5d–5e** (m2v PPtr/TrackedMap pointer structures, PAtomic atomics and AtomicInvariant; 56 more
acceptance ports, all matching): 1225 ported cases, **1025** reach Verus's verdict, **106** known differences (23
not comparable), **94** other mismatches: **85.3%** over the comparable ports (1025 of 1202). No port that matched
before regressed.

**After stdlib/syntax Phase B, batch 1** (no new ports): **1027** reach Verus's verdict, **106** known
differences, **92** other mismatches: **85.4%** over the comparable ports (1027 of 1202). Two ports newly match;
none regressed.

**After Phase B batch 2 and Phase C steps 1-2:** **1028** reach Verus's verdict, **106** known differences, **91**
other mismatches: **85.5%** over the comparable ports (1028 of 1202). One more port matches; none regressed.

Run `python3 tests/run_verus_port.py -j 3`. It reports three groups:
1. **Matches**: mojo2verus reaches Verus's verdict.
2. **Known differences** (`tests/verus_port/KNOWN_DIFFERENCES.md`): reviewed, deliberate. None is a soundness
   problem; every case that verifies where Verus fails was analysed. The categories:
   - `integer_ring` needs the Singular solver, which is not installed (not comparable).
   - Loop isolation is off.
   - Monomorphization: generic code is checked per instantiation.
   - `@wf` is checked at function boundaries.
   - Automatic spec versions expose a pure function's body.
   - Signed shift amounts are allowed.
   - Mojo-specific semantics: `x // 0 == 0`, wrapping `Int(u)`, IEEE float `==`, 64-bit `UInt`.
   - Error counts differ.
3. **Other mismatches**: translator gaps, listed per case in the manifests. Each is a rejection or a
   failed proof, never a wrong "verified".

A program whose generic code is never instantiated is reported as `NOT VERIFIED` for that code. The port runner
does not count such a vacuous "ok" as a match.

### Soundness issues found by the port (all fixed)
- Trait specs inherited by an impl were bound by parameter *name*, so an impl that swapped parameter names
  silently changed the spec's meaning. They are now bound by position (`fail/trait_param_renamed`).
- A `ref` argument of a pending coroutine is held by reference even when it is an `Int`. Assigning to it
  before the await is now rejected (`fail/async_ref_arg_assigned`).
- Mojo destroys a variable after its last syntactic use even while a task borrows it (MOCO-771). The translator
  now requires such variables to be used after the join (`fail/async_task_dangling_borrow`).
- Mojo accepts mutating a variable while a `ref` alias to it is live. The translator freezes the root
  (`fail/ref_alias_mutated`).

### DSL additions driven by the port
- **Bit-vector reasoning:** bitwise operators in specs and `by=bit_vector`, with fixed-width spec values.
- **Proof steps:**
  - `by=compute` / `compute_only`
  - `choose`
  - `by=reveal(f)`, `reveal_with_fuel` and `reveal(S.method)`
  - `old()` in body proofs, invariants and `decreases`
  - `f.ensures`
- **Ghost and spec values:**
  - ghost `var` / `=` / `+=` in proof functions
  - spec set literals, `Set[T]()`, spec slices and `x in xs`
  - spec list literals as Seqs, deep `==`
- **Executable code:**
  - struct patterns, tuple element assignment, read-only `ref` bindings
  - `List`/`Dict`/`Set` methods
  - `Codepoint`, `Array(fill=)`, `materialize`, constant arrays
  - `abort()` as unreachable
