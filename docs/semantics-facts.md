# Mojo 1.2.0 semantics facts

Mojo has no formal specification, so the translator models what the compiler does. These are the behaviors it
relies on, observed with `mojo run` on the pinned toolchain (`TOOLCHAIN.md`). The probe programs are in
`tests/facts/`, and `tests/diff/` checks each modeled behavior against Mojo.

## Integers

| Mojo behavior | In the translation |
|---|---|
| `Int` is 64 bits on x86-64 and AArch64 | assumed |
| Overflow wraps silently (`Int.MAX + 1 == Int.MIN`) | an error unless `@wrapping` / `--wrapping` |
| `//` floors and `%` takes the sign of the divisor (`-7 // 2 == -4`, `-7 % 2 == 1`) | modeled |
| `/` on Int values truncates toward zero (`-7 / 2 == -3`) | modeled |
| `/` on integer literals gives a float (`7 / 2` is 3.5) | folded exactly |
| An expression of integer literals is evaluated at compile time with arbitrary precision | folded exactly |
| `x // 0` and `x % 0` return 0 | require `b != 0`. Under wrapping, the result is 0 |
| `x / 0` is undefined | always requires `b != 0` |
| `MIN // -1` and `MIN % -1` give different results in different contexts, or trap | an obligation in every mode |
| A shift by the bit width or more is undefined | requires `0 <= s < bits` |
| `>>` on signed values is arithmetic | modeled |
| Negative exponent on integers aborts | requires `b >= 0` |
| Casts wrap modulo 2^bits (`UInt8(300) == 44`, `Int8(200) == -56`) | modeled |
| An out-of-range literal wraps (`var b: Int8 = 300` is 44) | rejected unless wrapping |
| `abs(MIN)` is `MIN` | an overflow obligation unless wrapping |
| `range(a, b, 0)` is empty | modeled |
| `range` over another integer type yields values of that type | modeled |

## Lists, Spans and Arrays

| Mojo behavior | In the translation |
|---|---|
| An out-of-range or negative index aborts | requires `0 <= i < len` |
| `List` is not implicitly copyable. Use `.copy()` or `^` | same |
| An unannotated `[1, 2, 3]` is an `Array[Int, 3]` | same |
| A slice is a view that aliases the list. An invalid slice aborts | a window on the list, with the bounds as obligations |
| A span index is checked against the window, not the base list | same |
| Mojo rejects using a span after the list is resized | same |
| `unsafe_subspan` and `unsafe_get` are unchecked | the window is an obligation |
| `Span.reverse()` misorders spans of length 2, 5, 6, 9, 10, ... | rejected |
| `xs.index(v)` raises `ValueError` when `v` is missing | modeled |
| `var [first, *mid, last] = xs` raises when the length does not fit. `mid` is a view | modeled |

## Dict, Set, Optional, Variant

| Mojo behavior | In the translation |
|---|---|
| Dict and Set iterate in insertion order. Reassigning a key keeps its position | modeled |
| `d[k]` of a missing key raises `DictKeyError[K]` | modeled, including the printed name |
| A dict literal with a repeated key keeps the last value | modeled |
| `Optional.value()` on an empty Optional aborts | requires a value |
| `opt[]` on an empty Optional raises `EmptyOptionalError` | modeled |
| `v[T]` on a Variant aborts when `T` is not active | requires `T` active |
| Dict or Set keyed by a struct hashes before comparing | verified for structs of integers and Bools. Other key types run but never verify |

## Strings

| Mojo behavior | In the translation |
|---|---|
| `len(s)` and `s[a:b]` are compile errors. Use `byte_length()`, `count_codepoints()`, `s[byte=a:b]` | same |
| `String` is implicitly copyable | same |
| `==` compares bytes. `<` is lexicographic on unsigned bytes | modeled |
| `find(t, start)` returns the byte offset or -1. An empty `t` gives 0 whatever `start` is | modeled |
| `s[byte=a:b]` aborts unless both ends are codepoint boundaries | an obligation |
| `strip` and `split()` use ASCII whitespace plus `\x1c`-`\x1e`, and return views | modeled as copies |
| `split(sep)` keeps empty parts. `split()` drops them | modeled |
| `replace("", t)` inserts `t` before every character | requires a non-empty pattern |
| `lower()` and `upper()` use full Unicode case mapping | modeled for ASCII strings |
| `splitlines()` breaks at bytes 9-13, 0x1c-0x1e, U+0085, U+2028 and U+2029 | runs exactly, opaque to proofs |
| `for c in s` yields one slice per codepoint | modeled |
| `hex`, `bin`, `oct` put the sign before the prefix (`-0x5`) | runs exactly, opaque to proofs |

## Functions, structs and errors

| Mojo behavior | In the translation |
|---|---|
| A `ref` argument is read-only unless its origin is mutable | read-only |
| `ref y = xs[3]` aliases the element, and `y` sees later writes to `xs[3]` | the alias re-reads its place |
| A non-generic overload wins over a generic one. No implicit conversion wins over one | modeled |
| `!=` needs `__ne__`, unless the struct conforms to `Equatable` | same |
| `a += b` on a struct needs `__iadd__` | same |
| `print(a, f(x))` evaluates every argument before printing | modeled |
| An uncaught error in `main` prints to stderr and exits with status 1 | modeled |
| `try` runs body, `else`, `finally`. There is one `except` clause | modeled |
| `with` calls `__exit__()` on normal exit. On an error, `__exit__(e) -> Bool` suppresses it by returning True | modeled |
| `assert` is a no-op at run time by default | a proof obligation |
| Unknown decorators are compile errors | specs are erased before `mojo build` |
| A capturing closure cannot be stored or returned | closures are lifted to functions with hidden arguments |
| `{var x}` captures are immutable. `{var x^}` moves `x` in | modeled |
| `for ... else` over `range` or another register-passable iterator can skip the `else` when optimizing | rejected |
| A walrus in a `while` condition whose variable is read after the loop does not build | not used |

## Destruction

| Mojo behavior | In the translation |
|---|---|
| A value is destroyed right after its last use | destructor calls are placed at those points |
| Values dying at one point are destroyed in reverse declaration order | modeled |
| The generated destructor destroys fields in declaration order | modeled |
| `_ = x` counts as a use of `x` | modeled |
| A `not Deinitable` value must be consumed by a `deinit self` method | used for ghost tokens |

A last use inside `try`, `with` or `match`, and values with destructors held in a List, Optional, tuple or
pointer, are rejected.

## Async and tasks

| Mojo behavior | In the translation |
|---|---|
| Coroutines are lazy. The body runs at `await` | modeled |
| A coroutine value is linear and must be awaited | same |
| A raising `async` function does not compile | rejected |
| An `async` function with a large body, awaited from another one, does not compile | no binary, so nothing to verify |
| Mojo does not check origins for coroutines or tasks. Two tasks can write the same list | the translator enforces disjoint footprints |
| A task that is never joined aborts at run time | joining is required |
| A value borrowed by a task is destroyed after its last syntactic use, even while the task runs (MOCO-771) | every borrowed value must be used after the join |
| `parallelize` is not in the 1.2 stdlib | use a loop of `TaskGroup.create_task` |

## SIMD

| Mojo behavior | In the translation |
|---|---|
| The width must be a power of two. One argument splats | same |
| Lane arithmetic has the scalar semantics, including wrapping and `// 0 == 0` | modeled per lane |
| `a == b` gives one Bool. Lane-wise comparisons are `a.eq(b)`, `.lt`, ... | modeled |
| `v[i]` is not bounds-checked | an obligation |
| `vectorize[w](n, body)` calls `body[w]` below `align_down(n, w)`, then `body[1]` for the tail | modeled |

## Memory

| Mojo behavior | In the translation |
|---|---|
| `alloc(Layout[T](count=n))` returns a linear `Allocation` that must be deallocated | a region with per-cell initialization |
| Reading unwritten memory and out-of-bounds accesses are undefined | obligations |
| Mojo's origin checker rejects use after `dealloc` | same |
| Untracked pointers (`unsafe_leak`, `MutUntrackedOrigin`, bitcast views) have no checks | verified against a ghost heap |
| `unsafe_bitcast[UInt32]` reads 4 bytes little-endian | modeled |
| `ArcPointer` copies share one value | modeled |
| A recursive `OwnedPointer` or `ArcPointer` field does not compile | rejected |
| `@align`, `size_of`, `align_of` follow C layout | modeled |

## Floats, reflection and the target

| Mojo behavior | In the translation |
|---|---|
| Floats are IEEE-754 and print like Python's repr | run exactly, opaque to proofs |
| Float `x // y` is `floor(x / y)`, including inf, nan and -0.0 | run exactly |
| Float `%` matches neither `fmod` nor Python | rejected |
| `IsTriviallyCopyable/Movable/Deinitable[T]` is True for scalars, SIMD, Codepoint and arrays of them, and False for String, List, Dict and tuples | modeled |
| `reflect[T].name()` prints `SIMD[DType.int, 1]` for Int and qualifies user structs by module | modeled for scalars, Bool, String, List and structs |
| Target queries (`is_x86()`, `has_avx2()`, `has_accelerator()`, ...) are compile-time Bools of the host | read from the installed Mojo when a program uses one, and rejected if Mojo is missing |

## Verus constraints that shape the output

| Verus | Consequence |
|---|---|
| No labeled blocks | `try` is a run-once loop with an error variable |
| Loops with `break` run under `loop_isolation(false)` | a plain `invariant` holds at the loop head, and facts at each `break` flow past the loop |
| `Vec` index assignment works through mutable references | `xs[i] = v` is emitted directly |
| Triggers cannot contain arithmetic (`r[p + k]`) | pointer facts are stated over (base, offset) pairs |
| `f64` and `f32` are uninterpreted | floats are opaque in proofs |
| A `type_invariant` struct cannot lend a field to a callee that may unwind | struct invariants are an explicit `wf()` |
| `core::mem::replace` is unsupported | `Variant.replace` only takes out trivially copyable values |
