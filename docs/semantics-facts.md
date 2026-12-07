# Mojo 1.2.0 semantics facts

The observed Mojo behavior the translation relies on. For contributors: phase names (Phase 2, 4a, ...) and `P<n>`
labels refer to the order in which features were built.

Pinned toolchains (see `TOOLCHAIN.md`): Mojo **1.2.0 (2016d0cd)** from PyPI, mblack grammar from
`modular/modular` tag `mojo/v1.2.0` (527d069e), Verus `c1438ab3` (2026-10-25) with Rust 1.99.1 and Z3 4.16.0.

Sources: **[run]** = observed with `mojo run` on the pinned compiler (probe files in `tests/facts/`);
**[doc]** = `Mojo/docs/site/...` at the pinned tag; **[std]** = stdlib source at the pinned tag.

## Integers
| Fact | Value | Source | Plan impact |
|---|---|---|---|
| `Int` width | 64-bit on x86_64/aarch64 (`Int.MAX == 2^63-1`); "not guaranteed" in general | [run], [doc] reference/numeric-types.mdx:218 | P16: pin target, `global size_of usize == 8` |
| `Int` is `Scalar[DType.int]` | alias since 1.0 | [doc] releases/v1.0.0.md:875 | `Int` and `Int64` are distinct DTypes but same width |
| Overflow | wraps silently (`Int.MAX + 1 == Int.MIN`, `UInt8(250) + 10 == 4`) | [run], [doc] numeric-types.mdx:666 | P1 strict mode stands |
| `//` | floors (`-7 // 2 == -4`, `7 // -2 == -4`) | [run] | P2 |
| `%` | sign of divisor (`-7 % 2 == 1`, `7 % -2 == -1`) | [run] | P2 |
| **`/` on Int values** | **truncates toward zero, returns Int** (`-7 / 2 == -3`) | [run], [doc] manual/operators.mdx:64 | **new**: map to `mojo_truncdiv` (≠ `//`) |
| `/` on literals | float (`-7 / 2 == -3.5`) | [run] | comptime literal folding must produce FloatLiteral → reject in phase 1 |
| **division by zero** | `//` and `%` **return 0** (no trap) | [run], [std] simd.mojo:1161-1214 | strict mode requires `b != 0` (stronger, sound); wrapping mode spec: `b == 0 ==> r == 0` |
| `/` by zero | unguarded `pop.div` → likely UB | [std] simd.mojo:1145 | always `requires b != 0` |
| `Int.MIN // -1`, `MIN % -1` | **unreliable** (observed by tests/qa/fuzz.py): `MIN` for both in some functions (so `%` is not the floor remainder 0), `0` for `%` in others, and a hardware trap where the optimizer sees the operands | [run] | strict and wrapping: require `!(a == MIN && b == -1)` (an obligation) |
| `1 << 64` | garbage (UB) | [run], [doc] operators.mdx:200 | P3 confirmed: `requires 0 <= s < 64` |
| `>>` on signed | arithmetic (`-8 >> 1 == -4`) | [run] | |
| `**` | `2 ** 10 == 1024`; negative exponent on ints aborts (nightly) | [run], [doc] nightly-changelog.md:115 | `requires b >= 0` |
| narrowing casts | wrap (`UInt8(300) == 44`, `Int8(200) == -56`) | [run], [doc] cheat-sheets/conversions.mdx:105 | P20: `mojo_cast_*` truncation specs |
| literal into narrow var | wraps silently (`var b: Int8 = 300` is 44) | [doc] types-and-literals.mdx:366 | translator rejects out-of-range literals (stricter) |
| `range(a, b, 0)` | empty range | [doc] v1.1.0.md:822 | |

## Collections and strings
| Fact | Value | Source | Plan impact |
|---|---|---|---|
| negative literal index | compile error | [run], [std] list.mojo:1478 | P4 simplified: no normalization |
| negative runtime index | out of bounds → abort ("valid range is 0 to n-1") | [run], [std] list.mojo:1488 | `requires 0 <= i < len` |
| bounds checks | on by default on CPU (`-D ASSERT=safe`), off on GPU, off with `ASSERT=none` | [doc] v1.0.0b1.md:463 | proofs of in-bounds remove the difference |
| `List` copy | not `ImplicitlyCopyable`; `var y = xs` is a compile error; use `.copy()` or `^` | [run] | P8 simplified: implicit clones never needed for List |
| unannotated `[1, 2, 3]` | `Array[Int, 3]`, not `List` | [doc] v1.0.0.md:159 | list literal typing needs the declared type |
| `List` slice | returns a `Span` (view), not a copy; invalid slice aborts | [doc] v0.26.1.md:523, v1.0.0.md:631 | §8.2 slice mapping → `&[T]` subrange |
| `List.insert` negative | aborts | [doc] v1.0.0.md:669 | |
| `Dict` iteration | insertion order (observed 3,1,2) | [run], [std] dict.mojo:22 | P18 iteration still rejected |
| `d[k]` missing | raises `DictKeyError[K]` | [run], [std] dict.mojo:891 | Result-typed |
| `len(String)` | compile error; use `byte_length()`, `count_codepoints()` | [run], [doc] v1.0.0b1.md:547 | P17 simplified |
| String indexing | keyword only: `s[byte=i]`, `s[codepoint=i]` | [doc] v0.26.2.md:680 | |
| `for c in s` | grapheme clusters | [doc] v1.0.0.md:863 | reject |
| `Optional.value()` on empty | aborts | [doc] reference/types.mdx:130 | `requires is Some` |
| truthiness | `Optional` truthy if present; `Bool(List)` True when non-empty; `if n:` on Int | [run] | P14 |

## Syntax (1.2 vs. plan's 0.25-era assumptions)
| Item | 1.2 state | Source |
|---|---|---|
| `fn` | **removed** (error); only `def` | [run], [doc] v1.1.0.md:565 |
| `def` raising | **not** implicit; needs `raises` / `raises T` | [doc] v0.26.2.md:28 |
| untyped args | not allowed (except `self`) | [doc] manual/functions.mdx:109 |
| default convention | `imm` (`read` removed in 1.1) | [doc] v1.1.0.md:160 |
| conventions | `imm mut var out ref deinit` | [doc] reference/keywords.mdx:208 |
| `alias` | removed; `comptime` | [doc] v1.1.0.md:565 |
| `@parameter if/for` | removed; `comptime if/for/match` | [doc] v1.1.0.md:170 |
| `constrained[...]()` | removed; `comptime assert cond, msg` | [doc] v1.0.0b2.md:976 |
| `where` | trailing clauses on fns/structs/comptime; params only | [doc] reference/function-declarations.mdx:251 |
| `@value`, `@register_passable` | removed; traits `RegisterPassable`, `TrivialRegisterPassable` | [doc] v0.25.6.md:164, v1.0.0b1.md:1079 |
| decorators | only built-ins (`@align @always_inline @deprecated @doc_hidden @export @fieldwise_init @implicit @inline @no_inline @staticmethod @unavailable`); **unknown → error "use of unknown declaration"** | [run], [doc] decorators/index.mdx:33 |
| copy/move/destroy | `__init__(out self, *, copy: Self)`, `__init__(out self, *, deinit move: Self)`, `__deinit__(deinit self)` | [doc] function-declarations.mdx:644 |
| structs | Movable by default, not Copyable by default; fields `var x: T` with no defaults | [doc] structs/index.mdx:133 |
| implicit declaration | **error**; `var` required | [run], [doc] v1.1.0.md:153 |
| `for` loop variable | immutable in the body | [run] |
| closures | `def f() {mut x, y} -> R:`; no escaping | [doc] closure-declarations.mdx:47 |
| lambdas | `lambda (z: Int) -> Int: expr`, typed, captures imm by default | [run], [doc] lambda-expressions.mdx:63 |
| errors | one `except` clause only; error type inferred; `raise "msg"` shorthand | [doc] manual/errors.mdx:106 |
| `match` / `if case` / `while case` | **new in 1.2** | [doc] v1.2.0.md:57 |
| `assert` statement | exists; desugars to `debug_assert` (runtime no-op by default) | [doc] v0.26.2.md:253 |
| async | unstable: `__async def` / `__await`; asyncrt private | [doc] v1.2.0.md:214, v1.1.0.md:649 |
| globals | file-scope `var` deprecated; no top-level code | [doc] v0.25.4.md:142 |
| reserved | `class del fn global nonlocal yield` | [doc] keywords.mdx:172 |
| imports | `from std.collections import ...` (implicit std import is an error) | [doc] v1.0.0b2.md:220 |
| docstring sections | custom labels (`Requires:`) allowed and ignored | [doc] reference/docstrings.mdx:223 |

## Decisions taken from these facts
1. Spec decorators + erasure stay the primary syntax (unknown decorators are rejected, confirmed).
   The fallback for bare `mojo build` compatibility is **docstring sections** (`Requires:`/`Ensures:`), which Mojo
   officially allows, instead of `#` comments.
2. `assert cond` (valid Mojo, runtime no-op by default) is accepted as a Verus `assert` obligation.
   Because the statement stays in the erased copy, it is equivalent to `prove(cond)`.
3. Arithmetic prelude: `mojo_floordiv`, `mojo_floormod` and `mojo_truncdiv` (for `/`) all `requires b != 0` in strict mode.
4. The builder accepts `imm` as the default convention and rejects `read/owned/inout/borrowed` as removed.

## Phase 2 probes (tests/facts/p2_*.mojo, all [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| `raise "msg"` | allowed; `print(e)` prints `msg` |
| typed `raises MyErr` | works; `except e:` binds a `MyErr` (`e.code`) |
| `try/except/else/finally` | order body → else → finally (no error); one `except` clause only |
| uncaught error in `main` | stdout unaffected; stderr `Unhandled exception caught during execution: boom`; **exit code 1** |
| `Optional` | `var o: Optional[Int] = 5` wraps implicitly; `None` assigns empty; `or_else`, `Bool(o)`, `o is None` work |
| `range(10, 0, -3)` | 10, 7, 4, 1 |
| `range(0, 10, 0)` | empty (no error) |
| casts | wrap modulo 2^bits: `UInt8(300)=44`, `Int8(200)=-56`, `Int(UInt.MAX)=-1`, `UInt(-1)=2^64-1`, `Int32(Int64(5e9))=705032704`, `UInt8(Int8(-1))=255` |
| tuples | `(1, 2)`, `t[0]`, `Tuple[Int, Bool]`, `var a, b = t`, `a, b = b, a` all work |
| `[1, 2, 3]` unannotated | Array: `arr[1] = 20`, `len(arr) == 3` |
| `__init__` overloads | resolved by arity/types; field-by-field init followed by mutation (`self.x += 1`) is allowed |
| defaults / keyword-only | `def f(a, b=10, *, c=100)`: `f(1)=111`, `f(1,2)=103`, `f(1,c=3)=14` |
| function overloads | by arity works |
| `__eq__` | user-defined, used by `==` |
| `with` | `__enter__` → body → `__exit__()`; on error `__exit__(e) -> Bool`, `True` suppresses and execution continues after the `with` |

## Verus features (tests/verus_features/*.rs, checked by the test harness)
| Feature | Status | Consequence |
|---|---|---|
| labeled blocks `'a: { break 'a v }` | **unsupported** | `try` is a run-once `loop { ...; break; }` plus an error variable |
| `loop_isolation(false)` + `invariant_except_break`/loop `ensures` | **rejected** | loops with `break` use plain `invariant`; facts at each `break` flow past the loop (verified); `loop_ensures(e)` becomes `assert(e)` after the loop |
| `return` inside `match` arms of a `let` | works | raising calls: `match f() { Ok(v) => v, Err(e) => return Err(e) }` |
| `ret matches Ok(v) ==> P`, `ret is Err` in ensures | works (parenthesize `matches` with `&&`) | raising-function specs |
| narrowing `as` casts | value unspecified unless in range | casts use in-range `as` plus floormod; fully verified |
| arrays `[T; N]`: `@`, index, `set`, index assignment | works | `Array[T, N]` |
| `Vec` index assignment (new-mut-ref) | works | `xs[i] = v` can be emitted directly |
| `Option::unwrap` | requires `is_some` | matches Mojo's abort on empty `.value()` |
| `!=` on structs | **not** derived from `__eq__`: needs its own `__ne__` (compile error otherwise; found by the `mojo build` oracle) |
| `print(a, f(x))` | all arguments are evaluated before anything prints (found by differential testing) |

## Phase 3 probes (tests/facts/p3_*.mojo, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| traits | `trait Shape:` with `...` for required methods and bodies for default methods; `struct Sq(Shape, Copyable)` |
| generic functions | `def total[T: Shape](a: T, b: T)`; type parameters are inferred from arguments (`ident(4)`) or explicit (`ident[Int](5)`) |
| generic structs | `struct Box[T: Copyable & Deinitable]` (a field of type `T` needs `Deinitable`); fields are typed `Self.T` |
| comptime | `comptime for i in range(n)` unrolls, `comptime if`, `comptime assert cond, "msg"`, local `comptime K = 3 * 4` |
| value parameters | `def rep[n: Int](x: Int)`, called as `rep[3](5)` |
| nested functions | `def add_k(y: Int) {k} -> Int:` captures `k` immutably; `{mut total}` captures mutably; changes are visible to the caller |
| lambdas | `lambda (z: Int) -> Int: z + k`, which captures free variables immutably |
| function-valued arguments | `def apply[f: def(Int) thin -> Int](x)` as a parameter; runtime closures as `f: Some[def(Int) -> Int]` (a bare `f: def(Int) -> Int` argument is a compile error) |
| `ref` arguments | read-only unless the origin is mutable; `x += 1` on a plain `ref x: Int` is a compile error |
| `@implicit` | `@implicit def __init__(out self, v: Int)` makes `len_m(42)` convert; it cannot be combined with `@fieldwise_init` |
| `match` | literal patterns, `case 2 \| 3:`, `case _:`, Optional `case .Some(v):` / `case .None:` |
| Dict | `d[k] = v`, `len(d)`, `k in d`, `d.get(k)` → Optional |
| Set | needs `from std.collections import Set`; `add`, `in`, `len` |
| comprehensions | `[v * v for v in xs]` and `[v for v in xs if v % 2 == 0]` into an annotated `List[Int]` |

## Verus features for Phase 3
| Feature | Status |
|---|---|
| `vstd::hash_map::HashMapWithView` / `hash_set::HashSetWithView` | verified wrappers whose view is `Map`/`Set`; `new()` needs `obeys_key_model::<K>()`, which `broadcast use vstd::std_specs::hash::group_hash_axioms` provides for every primitive integer type and `bool` |

## Phase 3b probes (tests/facts/p3b_*.mojo, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| `Variant[A, B]` | `from std.utils import Variant`; construction is `@implicit` from any member type (`var v: IB = 3`) or `IB(False)`; `v.isa[T]()`; `v[T]` aborts with `get: wrong variant type` (exit 1) when `T` is not active; `v.set[T](x)` replaces; `v.replace[Tin, Tout](x)` returns the old `Tout` (aborts if not active); `==` is equal type and equal value |
| iterator protocol | `for x in obj` calls `obj.__iter__()` once (a plain method suffices, `Iterable` conformance is optional), then `__next__(mut self) raises StopIteration -> Element` until `StopIteration`; the iterator struct must conform to `Iterator` and declare `comptime Element = T`; a struct with only `__next__` is not iterable |
| Dict iteration | insertion order; assigning an existing key keeps its position; `pop` then re-insert moves the key to the end; `for k in d` gives keys, `d.items()` entries `e.key`/`e.value`, `d.values()` values; `d.pop(k)` raises |
| Set iteration | insertion order; re-adding an element keeps its position |
| generic methods | `def get[k: Int](self)` called as `b.get[5]()`; `def mapped[T: Copyable](self, y: T) -> T` with `T` inferred |
| `String` | `ImplicitlyCopyable` (`var t = s` copies; mutating `t` leaves `s`); `len(s)` and `s[a:b]` are compile errors; `byte_length()`, `count_codepoints()` (`"héllo"`: 6 bytes, 5 codepoints) |
| String compare | `==`/`!=` byte equality; `<` is lexicographic on unsigned bytes, a proper prefix is smaller (`memcmp` then length) |
| `as_bytes()[i]` | a `Byte` (`UInt8`); negative literal index is a compile error; out-of-range aborts (`check_bounds`) |
| `find(t, start=0)` | byte offset of the first occurrence at or after `start`, else -1; **empty `t` returns 0 regardless of `start`**; returns -1 when `byte_length < len(t) + start` (raw `start`); negative `start` counts from the end, clamped at 0 (`"héllo".find("l", -2) == 4`) |
| other String ops | `startswith`, `endswith`, `t in s`, `count(t)`, `s + t`, `s += t`, `String(42)` → `"42"`, `String(-7)` → `"-7"`, `Bool(s)` is `byte_length() > 0`, `String()` is empty |
| `s[byte=a:b]` | a `StringSlice`; aborts unless `0 <= a <= b <= byte_length` and both ends are codepoint boundaries (`String span starts on2 which is not a codepoint boundary.`) |
| `List[String]` | literals, `append`, indexing work |

## Verus features for Phase 3b (tests/verus_features/)
| Feature | Status | Consequence |
|---|---|---|
| enums with `#[derive(PartialEq, Eq, Structural)]` | exec `==` is spec equality; `v is V0`, `v->V0_0`, `&`-returning getters with `unreached()` arms all verify (`enum_variant.rs`) | Variant |
| `core::mem::replace` | **unsupported** | `Variant.replace` only takes out trivially copyable values |
| `Seq::filter` / `map_values` in loop invariants | works with `reveal_with_fuel(Seq::filter, 1)` per step and an extensional assert after each push (`seq_filter_map.rs`) | exact filtered comprehension specs |
| `#[verifier::type_invariant]` | a `&mut` borrow of a field passed to a callee needs the callee to be `no_unwind` (vstd `Vec::push` is not) | ordered Dict/Set use an explicit `wf()` threaded by the translator instead |
| generic structs with a type parameter under `HashMapWithView` | need `#[verifier::reject_recursive_types(V)]` | `MDict_<K><V>` |
| `View` impls on prelude structs | `s@` works for `MString` (`Seq<u8>`) and the Dict/Set models (`Map`/`Set`) | specs keep the Phase 3 `Map`/`Set` views |

## Phase 4a probes (tests/facts/p4_*.mojo, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| async keywords | `async def` / `await` work but warn "experimental and unstable … do not expect correctness"; `__async def` / `__await` are the warning-free spellings |
| `async def main()` | rejected ("'main()' does not accept arguments") — sync code runs coroutines through the private `std.runtime._asyncrt._run` |
| coroutine values | **linear**: an un-awaited coroutine is a compile error ("abandoned without being explicitly destroyed"); `await c` needs `c^` |
| laziness | **lazy**: `var c = fill(xs, 1); var n = len(xs); __await c^` gives `n == 0` — the body runs at `await` (`p4_async_lazy.mojo`) |
| origins | **not enforced** for coroutines or tasks: reading or re-borrowing `mut` arguments of a pending coroutine compiles; two `mut` coroutines/tasks on the same list compile |
| `TaskGroup` race | two tasks appending to the same list: final length 1 or 2 across runs (a real data race, `p4_taskgroup_race.mojo`) — the translator must enforce disjoint footprints |
| unjoined task | runtime abort: `LLVM ERROR: destroying a non-available AsyncValue isn't implemented` |
| `create_task(coro).wait()`, `TaskGroup.create_task/wait`, `_run(coro)` | work for non-raising coroutines; `_run` rejects raising coroutines |
| raising async functions | **do not compile** (LLVM `musttail` lowering error), including `create_raising_task` and awaiting a raising coroutine inside an async function |
| `try` in async functions | works in a non-raising async function (rechecked in round 4); the `pop.cast_from_builtin` compiler crash seen in phase 4a was in a raising async function |
| prints inside a pending coroutine | compiler crash (`musttail`) or a hanging JIT when a coroutine that prints is created and awaited later. The cause: a callee that is not inlined cannot be awaited from an async function (at -O0, no nested await builds) |
| wrapping | `-Int.MIN == Int.MIN`, `x // 0 == x % 0 == 0` (all widths), `UInt(3) - 5 == 2^64 - 2`, `Int8(100) * 3 == 44`, `UInt8(200) * 200 == 64`, `Int128.MAX + 1 == Int128.MIN`, `UInt64.MAX * UInt64.MAX == 1`; `x >> 70` is garbage (UB) |

## Phase 4b probes (tests/facts/p4b_*.mojo, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| `SIMD[dt, w]` | `SIMD[DType.int32, 4](1, 2, 3, 4)`; one argument splats (`SIMD[DType.int32, 4](10)`); `w` must be a power of two (`SIMD[.., 3]` is a compile error); `Int32` is `Scalar[DType.int32]` = `SIMD[DType.int32, 1]`; `len(v) == w` |
| lane arithmetic | `+ - * // % & \| ^ << >>` and unary `-` per lane with the scalar semantics: wrap silently (`Int8` lanes `100 + 100 == -56`), `//`/`%` by zero lane give 0; a literal or a scalar operand broadcasts (`a * 2`, `a + Int32(1)`) |
| comparisons | `a == b` / `a != b` give one `Bool` (all lanes equal / some lane differs); lane-wise masks via `a.eq(b)`, `.ne`, `.lt`, `.le`, `.gt`, `.ge` (`SIMD[DType.bool, w]`); `a < b` on vectors is a compile error ("only defined for Scalars") |
| reductions | `reduce_add` (wraps: 8 × `UInt8(250)` → 208), `reduce_mul`, `reduce_max`, `reduce_min`; masks: `reduce_and`, `reduce_or`; `mask.select(a, b)` lane-wise |
| indexing | `v[i]` reads a lane, `v[i] = x` writes one; an out-of-range index is **not checked** (`a[6]` on a 4-lane vector read 0: undefined) |
| printing | `[11, 12, 13, 14]`, Bool lanes `[True, False, ...]` |
| `vectorize[w](n, body)` | `from std.algorithm import vectorize`; `body` is a nested `def body[width: Int](i: Int) {captures}`; calls `body[w](0)`, `body[w](w)`, … below `align_down(n, w)`, then `body[1](i)` for the tail, in increasing order, for any `unroll_factor` (`vectorize[2, unroll_factor=2](7, body)`: 0, 2, 4 with width 2, then 6 with width 1); `assert size >= 0` |
| `parallelize` | **not in Mojo 1.2's stdlib**: it moved to MAX (`max.algorithm`, a separately licensed package the pinned toolchain cannot import). The equivalent with the stdlib is a `for` loop of `TaskGroup.create_task(...)` then `wait()` |
| parallel-for with TaskGroup | `for i in range(8): tg.create_task(work(xs, i))` with `work` writing only `xs[i]` gives the sequential result (3 runs) |

## Phase 4c probes (tests/facts/p4c_*.mojo, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| allocation | `from std.memory.alloc import alloc, dealloc, Layout`; `var a = alloc(Layout[T](count=n))` is a linear `Allocation` (must be `dealloc(a^)`ed on every path); `a.unsafe_ptr()`, `len(a)`, `a.layout().count()` |
| pointers | `UnsafePointer` is a deprecated alias of `Pointer[T, origin]`; `p.unsafe_offset(i)` (`p + i` is deprecated), `p.unsafe_offset(i).unsafe_write(v)` initializes, `p[]` and `p[unsafe_offset=i]` read/write (positional `p[i]` is deprecated), `p.unsafe_load[width=w]()` / `p.unsafe_store(v)` (SIMD; `load`/`store` deprecated), `p == q` |
| pointer parameters | `p: Pointer[mut=True, Int32, _]` (inferred origin); `Pointer[Int32, MutAnyOrigin]` does not accept a pointer into an allocation |
| undefined behavior | reading memory that was never written returns garbage (`-264704`); out-of-bounds accesses are unchecked; using a pointer after `dealloc` is rejected by Mojo's origin checker ("use of uninitialized value") |
| SIMD shuffles | `shift_left[1]` of `[1,2,3,4]` is `[2,3,4,0]`, `shift_right[1]` `[0,1,2,3]`, `rotate_left[1]` `[2,3,4,1]`, `rotate_right[1]` `[4,1,2,3]`, `reversed()` `[4,3,2,1]`, `shift_left[4]` all zeros; `reduce_mul` wraps (`Int8` 16·16·1·3 = 0); 128-bit `reduce_add` wraps |
| task argument lifetime | Mojo destroys a value after its last *syntactic* use and does not count a running task as a use (MOCO-771): `tg.create_task(bump(ys, xs, i))` with `xs` unused after `tg.wait()` read freed memory (garbage in `ys[0]`, 300/300 runs under `mojo run`); a `mut` list unused after the join crashed AsyncRT (segfault); using the list after the join fixes both (0/1500). `Int` arguments are copied. The translator therefore requires every root a coroutine/task holds by reference to be read by executable code after the await/join (`fail/async_task_dangling_borrow`) |
| floats | IEEE-754 (`1.0/0.0 = inf`, `0.0/0.0 = nan`, `nan == nan` is False, `-0.0`); printed like Python's repr (`1.0`, `0.1`, `1e+20`, `1e-05`, `123456789.0`, Float32 `0.33333334`); `Int(Float64)` is restricted (an integer-only SIMD constraint in this context) |

## Verus features for Phase 4c
| Feature | Status | Consequence |
|---|---|---|
| triggers containing arithmetic (`r[p + k]`) | rejected ("Could not automatically infer triggers") | pointer facts are stated through `ptr_get(r, base, k)` / `ptr_is_init(r, base, k)` over (base, offset) pairs; `write` and stores state their effect for every pair, and `unsafe_offset` invokes a proved shift lemma |
| `f64` / `f32` | arithmetic and comparisons are accepted and **uninterpreted** (`x == x` and `1.5 + 2.0 == 3.5` are not provable) | floats are opaque values: sound for any IEEE behavior, including NaN |
| float negation | unsupported | prelude `mojo_neg_f64/f32` (no specification) |

## Facts found while porting Verus's tests ([run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| range over other integer types | `for i in range(n)` with `n: UInt32` (or `range(UInt64(0), m)`) yields values of the bound's type (`var x: Int = i` is rejected) |
| struct patterns | `match p: case Pair(a=var x, b=y):` binds copies of the fields (`x += 1` does not change `p`); a struct pattern of binders always matches |
| `ref` bindings | `ref x = v[0]` aliases the element: Mojo accepts `v[0] = 5` while `x` is live, and `x` then reads 5 |
| default `__ne__` | a struct conforming to `Equatable` with only `__eq__` gets `a != b` = `not (a == b)` |
| `Codepoint` | `Codepoint.ord("ž").to_u32() == 382`; `ord("c")` is an `Int` |

## Phase 5 probes ([run] on Mojo 1.2.0; pinned by tests/diff/p5a_*.mojo)
| Fact | Observed |
|---|---|
| whitespace | `strip`/`lstrip`/`rstrip` and `split()` use the ASCII set `\t \n \v \f \r`, space, and `\x1c`–`\x1e` |
| `strip` family, `split()` | return `StringSpan` views (`List[StringSpan]` for `split`); the source cannot change while a view is live (origin checks), so the translator models the results as copies |
| `split(sep)` | keeps empty parts (`"a,,b".split(",")` is `["a", "", "b"]`); `split()` splits on runs of whitespace and drops empty parts |
| `replace("", t)` | inserts `t` before every character; not modeled (an obligation that the pattern is non-empty) |
| `lower()`/`upper()` | full Unicode case mapping (`"Ä".lower()` is `"ä"`); modeled for ASCII strings only (an obligation) |
| string slicing | no positional slicing: only `s[byte=a:b]` / `s[codepoint=a:b]`; negative bounds abort at run time |
| `codepoints()` | iterates `Codepoint` values (not yet modeled: needs a UTF-8 decoding model) |
| String keys | `Dict[String, V]` / `Set[String]`; a missing key raises `DictKeyError[String]()` |
| Dict literals | `{k: v, ...}` iterates in source order; a repeated key keeps one entry with the last value |
| List slices | `xs[a:b]`, `xs[::k]` are views aliasing the list (`ys[0] = 99` changes `xs[1]`); an out-of-range or negative bound aborts; using a slice after mutating the list is rejected by Mojo's origin checker |
| `Span` | `Span(xs)`, parameters `Span[T, _]` / `Span[mut=True, T, _]`; writes through a mutable span reach the list |
| linear types | `@explicit_destroy("msg") struct T(Movable, not Deinitable)` with `def done(deinit self)`; Mojo rejects dropping one ("abandoned without being explicitly destroyed") and copying it; moves are `^` |
| atomics | `from std.atomic import Atomic`; `Atomic[Int64](0)`, `fetch_add(1)` (needs `mut self`), `load()`; several TaskGroup tasks may share one atomic through `mut` arguments (Mojo allows it; 4000/4000 increments observed) |

## Phase 5b probes (tests/facts/p5b_*.mojo and probes, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| slice bounds | `xs[3:1]` aborts ("slice start index 3 is greater than slice end index 1"), `xs[2:10]` aborts ("slice end index 10 is out of bounds"), `xs[-2:]` aborts (no negative indices); `len(xs[3:3]) == 0` |
| span indexing | `s[i]` outside the window aborts even when the base list is longer ("index 5 is out of bounds, valid range is 0 to 1") |
| aliasing spans | two live mutable spans of one list are accepted and see each other's writes; writing `xs[0]` directly while a span is live is accepted and coherent (same buffer) |
| invalidation | `xs.append`/`xs.clear` while a span is live, then using the span: rejected ("use of invalidated interior reference"); reading `xs` directly can also invalidate a span for later use |
| `copy_from` | exists; aliasing source/destination spans of one list are rejected at compile time; the model requires equal lengths |
| `unsafe_subspan` / `unsafe_get` | unchecked: `s.unsafe_subspan(offset=2, length=5)` past the window reads beyond it (undefined behavior) — the model requires the window |
| `fill` | exists and writes every element of the window |
| **`Span.reverse()` bug** | misorders spans whose length is 1 or 2 mod 4 (lengths 2, 5, 6, 9, 10, ...; e.g. `[0,1,2,3,4]` becomes `[4,1,2,3,0]`), for Int64 and UInt8 elements; `List.reverse()` is correct (`tests/facts/p5b_span_reverse.mojo`). The translator rejects `Span.reverse()` |
| Arrays | `Span(arr)` over an `Array[T, N]` works and writes reach the array |

## Phase 5c probes ([run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| linear structs | `@explicit_destroy("msg")` requires `struct T(Movable, not Deinitable)`; dropping one is rejected ("'t' abandoned without being explicitly destroyed: msg"); its `def done(deinit self)` destroys it; `t^.done()` consumes it |
| moves | using a value after `t^` is rejected ("use of uninitialized value"); a `mut t: T` argument borrows it; `var t: T` takes ownership |
| non-copyable tuples | `var a, b = f()` cannot unpack non-copyable values (it copies), and fields cannot be moved out of a struct value ("destroyed out of the middle of a value"); only one `out` argument per function. So the m2v cell is created in two steps: `var perm = PointsTo[T](); var cell = PCell[T](perm)` |
| packages | `mojo build -I mojo_lib` / `mojo run -I mojo_lib` import `from m2v import PCell, PointsTo` |

## Verus features for Phase 5c (tests/verus_features/tracked_tokens.rs)
| Feature | Status | Consequence |
|---|---|---|
| `pub tracked struct` with `pub ghost` fields, `proof fn new(..) -> (tracked result: T)`, `tracked &mut self` / `tracked self` methods | verified | `@ghost` structs are tracked structs; constructors and methods are proof functions |
| `Tracked(t): Tracked<&T>` / `Tracked<&mut T>` / `Tracked<T>` exec arguments, `-> (r: Tracked<T>)`, `let tracked mut t = T::new(..)`, `let Tracked(u) = f()` | verified | token arguments, results and locals in executable code |
| `vstd::cell::PCell` (`empty`/`put`/`take`/`replace`/`borrow`/`into_inner`) | verified, deprecated in favor of `cell::pcell` (which has no uninitialized state) | the m2v cell maps to the deprecated cell, as Verus's own `cell_lib.rs` tests do |

## Phase 5d/5e probes ([run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| `OwnedPointer` | `OwnedPointer(5)`, `p[]` reads and writes, moves (`p^`), struct fields and List elements work; a recursive `Optional[OwnedPointer[Node]]` field does not compile ("field 'next' has non-'Deinitable' type"), also as `Self` or with `Deinitable`/`Copyable` (`tests/facts/p5d_owned_pointer.mojo`): OwnedPointer builds no linked structure, so it is rejected |
| heap allocation | `alloc[T](1)` (deprecated untracked form) returns `Pointer[T, MutUntrackedOrigin]` with `unsafe_write`, `p[]`, `free()`; the Layout-based `alloc` returns a linear `Allocation`. A struct holding `Optional[PPtr[Node]]` (a pointer wrapper) compiles, so `m2v.PPtr` builds linked nodes |
| generic destruction | a struct generic in `T` that overwrites a `T` needs `T: Deinitable` |
| ref results | `def f(mut self) -> ref [self.field] T` returns a mutable reference (used by `m2v.TrackedMap` borrows) |
| `std.atomic.Atomic` | `Atomic[UInt64](v)` (the type parameter is a scalar type, not a DType) has `load`, `store`, `fetch_add`, `fetch_sub`, `compare_exchange(expected, new) -> Bool`, in-place `max`/`min`; no swap or bitwise fetch operations; `Atomic[Bool]` has no `load` (m2v uses UInt8) |
| context managers | `with mgr as x:` binds the owned result of `__enter__`; it can be passed as a `mut` argument in the body |
| closures | capturing closures cannot be passed as runtime values (`TODO: capturing closures cannot be materialized`) |

## Verus features for Phases 5d/5e (tests/verus_features/pptr_stack.rs, atomic_invariant.rs)
| Feature | Status | Consequence |
|---|---|---|
| `simple_pptr::PPtr` | `new(v)`/`empty()` return the permission; `read` needs `V: Copy`; `free` requires the memory to be uninitialized (`take` first, or `into_inner`) | PPtr contents are integers, Bool or ImplicitlyCopyable structs; the obligations follow vstd |
| `Tracked<S>` ghost-state fields | `self.gs.borrow_mut().perms.tracked_insert(k, p)` in proof blocks; computing `k` from `self.gs@` inside the same call is a Rust borrow error | ghost keys are bound to `let ghost` locals first |
| `open_atomic_invariant!` | at most one atomic operation and no non-atomic calls (not even `Result::is_ok`) inside; the predicate must hold at the end ("Cannot show invariant holds at end of block") | compare-exchange results are stored in a temporary and turned into a Bool after the block |

## Facts found by the QA tools (tests/qa/, [run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| integer literal expressions | an expression made only of integer literals is evaluated at compile time with arbitrary precision (IntLiteral): `1 * ((9223372036854775807 * (-5)) % m)` does not wrap in the middle, even in `@wrapping` code. The translator folds such expressions exactly (`tests/diff/qa_intliteral_fold.mojo`) |
| `MIN // -1`, `MIN % -1` | see the division table above: results vary with context, so they are obligations in every mode (`tests/fail/qa_wrapping_min_div.mojo`; probe `tests/facts/qa_min_div.mojo`: `div -32768 rem 0`, and a loop whose two `MIN // -1` results differ) |
| `for ... in range(...)` with `else` | **miscompiled**: with optimization (`mojo run`, `mojo build`) the `else` block is skipped in many loops (constant bounds, an empty range, a loop with an untaken `break`); `mojo build -O0` runs it. Loops over a List, Span, Dict or user iterator, and `while ... else`, run it. Found by fuzz seed 0; probe `tests/facts/qa_for_range_else.mojo`. The translator rejects the construct (`tests/fail/qa_for_range_else.mojo`) |
| `abs(MIN)` | `MIN` (wraps) for every signed width. An overflow obligation in strict code; wrapping under `@wrapping` (`tests/diff/qa_wrapping_abs.mojo`) |
| an async function with a big enough body (two `List.append`s, or a few checked `//` and `%`), awaited from another async function | **does not compile** in Mojo 1.2: "cannot guarantee tail call due to mismatched return types", LLVM lowering fails (once: "pure virtual method called" at run time). A smaller body, or running the function directly with `_run`, works. No binary, so no verified claim is affected; found by fuzzing, probe `tests/facts/qa_async_two_appends.mojo` |

## Facts for the manual examples, batch 2 ([run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| `std.sys.has_accelerator()`, `is_gpu()` | compile-time Bools of the build target. **Assumption:** translations target the CPU host they are compiled on (x86-64 or AArch64 Linux, no accelerator), the same assumption as `Int` being 64 bits; both are `False` (`tests/diff/qa_comptime_misc.mojo`) |
| `Int.is_power_of_two()` | `False` for 0 and for negative values (`Int(-8)`), `True` for 1 |
| `SIMD[...]()` and `{}` of a SIMD | every lane 0 |
| `abs(x)` of a float | the sign bit cleared: `abs(-0.0)` prints `0.0` |
| `Int8(x)` of an `Intable` struct | `x.__int__()`, then the Int conversion (truncating to 8 bits: `Int8(Seven(300))` is 44); `Float64(x)` of a `Floatable` one calls `__float__` |
| `alloc[T]({count = n})` | an `Allocation[T]` (with `unsafe_ptr()`, freed by `dealloc(a^)`). The deprecated `alloc[T](count=n)` returns a bare `Pointer` instead (no `unsafe_ptr`); the translator rejects it |
| `ArcPointer[T]` | `ImplicitlyCopyable`; every copy refers to the same value, and a write through one copy (`q[] = 20`, `q[].append(3)`, `q[][k] = v`) is seen through the others (`tests/diff/qa_arc_pointer.mojo`) |
| `@align(n)`, `size_of`, `align_of` | C layout: fields in order with padding; `@align(n)` raises the alignment and pads the size to it, never lowers it; an empty struct is (0, 1); `String` and `List` are (24, 8) (`tests/diff/qa_layout.mojo`) |
| `reflect[T].name()` | `SIMD[DType.int, 1]` for Int (every scalar is `SIMD[DType.x, 1]`), `Bool`, `String`, `List[...]` unqualified, a user struct qualified by its module (`tests.Pt`, `tests.Box[SIMD[DType.int, 1]]`); Optional, Dict and Tuple print stdlib-internal parameters, so the translator rejects them. The default Writable spells type parameters the same way, without qualifying the struct itself |
| `with` and errors | a manager with only `__exit__(self)`: when the body raises, `__exit__()` runs, then the error propagates. With a generic `__exit__[E](self, err: E) -> Bool`, Mojo calls that one with the body's error, of its own type (`True` suppresses it); a body that cannot raise runs only `__exit__(self)` (`tests/diff/qa_with_generic_exit.mojo`). A typed non-`Error` `__exit__(self, e: T)` stays rejected |
| overloads | an applicable overload without compile-time parameters wins over a generic one (`f(1)` calls `f(x: Int)`); one whose arguments need no implicit conversion wins; `(x^).m()` selects a `var self` overload, a borrowed receiver the `ref self` one |
| `a += b` on a struct | calls `__iadd__`; without it Mojo rejects `+=` (no fallback to `__add__`). `b.__radd__(a)` is used when only the right operand defines the operator |
| `var [first, *mid, last] = xs` | raises "list pattern does not match value length" when the length does not fit; `first`/`last` are copies, `mid` is a view of the List (it sees later writes); `var (a, b) = t` destructures a tuple |
| chained declarations | `var x = var y = var z = e` evaluates e once, each name a copy of the next; in `ref a = var b = e`, a is b's storage |
| `ref y = xs[3]` then `xs[3] = 77` | allowed; y reads 77 (the alias re-reads its place) |
| out-of-range integer literals | truncated to the width: `var a: Int8 = 300` is 44, `var u: UInt8 = -1` is 255. The translator wraps them only under `@wrapping`/`--wrapping` and rejects them otherwise (they are likely mistakes) |
| `Span.swap_elements(a, b)` | raises "index out of bounds (length: n, a: .., b: ..)" on an out-of-range index; the model requires both indices in bounds (an obligation here) |
| `return v` with an `out` argument | v is the result (it replaces the argument's value) |
| `abi("C")` on a lambda or function type | the calling convention for foreign callers; a call from Mojo behaves the same |

## Facts for the manual examples, batch 3 ([run] on Mojo 1.2.0)
| Fact | Observed |
|---|---|
| `/` on integer literals | a FloatLiteral: `7 / 2` is 3.5, `8 / 2` is 4.0, `-7 / 2` is -3.5 (folded exactly; `//` stays an IntLiteral). `/` on `Int` values truncates (`-7 / 2` is -3). The translator used Int division for literals before: a divergence no corpus program had reached (`tests/diff/qa_literals_misc.mojo`) |
| `x // y` on floats | `floor(x / y)`, including inf, nan and -0.0 (`7.0 // 0.1` is 70.0, Python gives 69.0). Float `%` matches neither `fmod` nor Python's rule; it stays rejected |
| `Float64(s)` of a String | `atof`; raises on bad input. Opaque to proofs; the run parses plain decimals only (`tests/fail/qa_atof_can_raise.mojo`) |
| a value parameter `value: Scalar[dtype]` | keeps its type: `value * value` with `Int32(100000)` is Int32 arithmetic (wraps) (`tests/fail/qa_scalar_param_overflow.mojo`) |
| `p.unsafe_strided_load[width=w](s)` / `unsafe_strided_store[width=w](v, s)` | lanes at `p + k*s`; `~v` on an integer vector is lane-wise bitwise not (`tests/diff/qa_strided_simd.mojo`) |
| set and dict comprehensions, several clauses | nested loops in clause order; per iteration the condition, then the key, then the value (`tests/diff/qa_comprehensions_multi.mojo`) |
| `origin_of(x).mut` of a `ref x` argument | `True` for a `mut` argument or a `var` local, `False` for an `imm` argument (`tests/diff/qa_closure_siblings.mojo`) |
| `{var x}` captures | immutable inside the closure (`n += 1` is rejected); `{var x^}` moves `x` in, and the closure may mutate it. A closure owning non-copyable state cannot itself be captured by value |
| `IsTriviallyCopyable/Movable/Deinitable[T]` | all True for scalars, SIMD, Codepoint, StaticString, `Array[Int, n]`, `Optional[Int]`; (False, True, False) for String, List, Dict; all False for `Tuple[Int, Int]`; a struct: no custom copy init (even a fieldwise one) / move init / `__deinit__` respectively, and every field trivial; copies need `Copyable` (`tests/diff/qa_trivial_predicates.mojo`) |
| field reflection | `reflect[T].field_count()`, `field_names()`, `field_types()[k]`, `field["n"].T`, `field_ref[k](x)`, `field_offset[index=k]()` (C layout); `reflect` needs no import (`tests/diff/qa_reflection_fields.mojo`) |

## Facts for the manual examples, batch 4 ([run] on Mojo 1.2.0)
| Fact | Observed / modeled |
|---|---|
| untracked memory (`Pointer[T, MutUntrackedOrigin]`, `alloc(...).unsafe_leak()`, `.into_thin()`, `ThinAllocation[T]` fields, `ThinAllocation(unsafe_owned_ptr=p)`) | run-time heap cells (`m2v_heap`); every operation requires `m2v_untracked()`, which nothing proves, so such programs never verify. A use after free, an uninitialized read or a null dereference stops the run (undefined in Mojo) (`tests/diff/qa_untracked_memory.mojo`, `tests/fail/qa_untracked_never_verifies.mojo`) |
| `p.unsafe_bitcast[UInt32]()` of byte memory | reads and writes 4 bytes little-endian (the host's order); offsets in UInt32 steps (`tests/diff/qa_bitcast_views.mojo`) |
| `s.unsafe_ptr()` of a String | an immutable pointer (writes through it are compile errors); `origin_of(p).mut` prints True. Modeled by an untracked copy of the bytes |
| `hex(x)` | `0x` and lowercase digits; negative values `-0x5` (also `Int8(-1)` is `-0x1`) |
| `Pointer[T, _]` without `mut=` | the mutability is inferred; the translator treats it as read-only |
| `-> Span[T, origin]` returning `Span(arg)` | a view of the argument: a call denotes that span (`tests/diff/qa_span_view_fn.mojo`) |
| thin function values | returned, stored in fields and Lists, reassigned, given as defaults: an enum of the functions used as values and a dispatcher; calls through them have no specification (`tests/diff/qa_function_values.mojo`, `tests/fail/qa_fn_value_opaque.mojo`) |
| `simd_width_of[DType.float32]()` | the host's: 16 with AVX-512 (64-byte registers); a run-time query here, opaque to proofs |
| `0.1 + 0.2 == 0.3` on literals | True (FloatLiteral arithmetic is exact); on Float64 values False |
| `reflect[Optional[T]].name()` | `std.collections.optional.Optional[<T's name>]`; a struct's value parameter prints as `5 : SIMD[DType.int, 1]`, a Bool one as `True` |
| `get_linkage_name[f]()` | `<module>::f(::SIMD[DType.int, 1])` (parameter types as reflected names) |
| Dict / Set keyed by a struct | a run-time model: lookups compare keys with the struct's `==` in insertion order; it never verifies. **Difference:** Mojo hashes before comparing, so keys equal by `==` with different hashes (`0.0` and `-0.0` fields) could be distinct in Mojo |

| ASAP destruction: when `__deinit__` runs | right after the value's last use. Several values dying at one point: reverse declaration order (temporaries, declared last, first). A named value used only through a field access, or as an argument of a builtin, dies at the end of its statement; an argument or receiver of a call to a program function dies right after that call (`y.m() + show(1)` destroys `y` before `show` runs). An unused value dies right after its declaration; an unused owned (`var`) argument at the start of the callee's body. A value used in one branch only dies after its last use there, and at the start of the other branch; a value used in a loop, after the loop. On `raise` and `return`, the live values die in reverse declaration order before control leaves (`tests/diff/qa_asap_destruction.mojo`) |
| `a + (b - c) * d` on a struct with a destructor | destroys c, b, the intermediate `b - c`, d, the intermediate product, a, and the final result after the statement using it (the manual's documented order; `tests/diff/qa_destroy_recorder.mojo`) |
| the generated destructor | destroys the fields in declaration order; an explicit `__deinit__` destroys the fields it never uses at its start, and the others after their last use in its body; a field moved out (`self.f^`) is not destroyed |
| `_ = x` | a use of `x` (it extends the value's life to that statement); `_ = f()` destroys the result at once |
| `not Deinitable` types | have no destructor: a value must be consumed by a `deinit self` method (`value^.cleanup()`); `T.__deinit__(value^)` runs the destructor explicitly |
| modeled destruction | each struct with a destructor gets `m2v_drop(self)`; the emitter places the calls by the rules above (a statement-level liveness pass, with calls hoisted into temporaries in evaluation order). Destructors are verified code (`tests/fail/qa_dtor_is_verified.mojo`). Rejected: a last use inside `try` (other than a transfer in its first statement), `with` or `match`; values in Lists, Optionals, tuples or pointers; reassigning a live value; `break`/`continue` with live values declared in the loop; ImplicitlyCopyable types with a destructor; several fields of `self` dying at one point (`tests/fail/qa_dtor_unplaced.mojo`) |
| an origin-erased pointer to a local (`Pointer(to=events).unsafe_origin_cast[MutUntrackedOrigin]()`, directly or returned by a function) | the local moves into untracked memory (a one-cell block) for its whole life, so writes through the pointer are seen by later reads of the name; run-time only |
| `allocation.unsafe_span()` | the cells from the pointer to the end of its block: `fill`, `[i]`, `len`, and printing as `[0, 0, 1]` |
| Dict/Set keyed by a struct of integers and Bools (no custom `__eq__`/`__hash__`) | verified: an association list with distinct keys; `d[k]` of a missing key raises `DictKeyError[Pt]()` (observed: the unqualified struct name) (`tests/diff/qa_struct_keys_verified.mojo`) |
| an owned `Allocation[T]` field used through `unsafe_span()` | verified as an owned region: `fill`, `[i]`, `[i] += v`, `len`, printing as `[0, 0, 1]`; an uninitialized read is an obligation (`tests/diff/qa_owned_allocation.mojo`) |
| calls through function values | verified: the dispatcher's contract is `call_requires`/`call_ensures` of each variant's function (`tests/pass/qa_fn_value_verified.mojo`) |
| untracked memory, verified | a ghost heap per element type; a read needs the block live and the cell initialized, `free` needs the block's start, a dangling or foreign pointer is never live (`tests/pass/qa_heap_*`, `tests/fail/qa_heap_*`) |
| `CompilationTarget.is_x86()` and the other no-argument target queries | compile-time Bools of the host, observed on the test machine (Linux, x86-64): `has_sse4/avx/avx2/avx512f/intel_amx/fma/vnni`, `is_x86`, `is_linux` True; the NEON, ARM, RISC-V, Apple and macOS ones False (`tests/diff/qa_target_queries.mojo`) |
| `s.splitlines()` | line boundaries are bytes 9..13 (tab included), 0x1c..0x1e, U+0085, U+2028, U+2029; `\r\n` is one boundary; no empty last line after a final newline; `keepends=True` keeps each boundary (`tests/diff/qa_splitlines_edges.mojo`) |
| `for c in s` over a String | one StringSlice per codepoint; `print(Codepoint(233))` and `String(c)` give the character `é` (`tests/diff/qa_string_iteration.mojo`) |
| `opt[]` of an empty Optional | raises `EmptyOptionalError[SIMD[DType.int, 1]]()` for Int (`[String]()`, `[Bool]()`) (`tests/diff/qa_optional_index.mojo`) |
| `xs.index(v)` of a missing value | raises `ValueError: Given element is not in list`; `start`/`stop` count from the end when negative and are clipped (`tests/diff/qa_list_index_splitlines.mojo`) |
| `bin(x)`, `oct(x)`, `prefix=` | `0b101`, `-0b101`, `0o10`, `0b0`; Bool is `0b1`; `prefix=` replaces the prefix, after the sign (`tests/diff/qa_radix_chr.mojo`) |
| printing a tuple | `(1, a, True)` (Strings unquoted), a one-element tuple `(3,)`; `divmod(-7, 2)` is `(-4, 1)` (`tests/diff/qa_tuple_print_divmod.mojo`) |
| tuple ordering | lexicographic over the elements (`tests/diff/qa_tuple_ops.mojo`) |
| `rotate_bits_left[s](x)`, `rotate_bits_right[s](x)` | a rotation by `s` modulo the bit width (negative `s` rotates the other way); `bit_reverse`, `byte_swap` on the value's bit pattern (`tests/diff/qa_bit_exact.mojo`) |
| StringLiteral methods | `"abc".upper()`, `find`, `split`, `strip`, `count` exist; `replace`, `removeprefix` and `"abc"[1]` do not (Mojo rejects them) |
| `String.as_string_slice()` | does not exist in Mojo 1.2 (the vendored source is newer); `StringSlice(s)` does |
