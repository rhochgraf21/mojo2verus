# Mojo 1.2.0 semantics

Mojo has no formal specification. This page lists the behavior of Mojo 1.2.0 that mojo2verus relies on, which we found by running small programs (in `tests/facts/`). The programs in `tests/diff/` check that the translation behaves the same way.

The right column says what mojo2verus does differently or needs you to prove. If it's empty, the translation does what Mojo does.

## Integers

| Mojo | mojo2verus |
|---|---|
| `Int` is 64 bits on x86-64 and AArch64 | |
| Overflow wraps silently (`Int.MAX + 1 == Int.MIN`) | an error unless you use `@wrapping` or `--wrapping` |
| `//` floors and `%` takes the sign of the divisor (`-7 // 2 == -4`, `-7 % 2 == 1`) | |
| `/` on Int values truncates toward zero (`-7 / 2 == -3`) | |
| `/` on integer literals gives a float (`7 / 2` is 3.5) | |
| An expression of integer literals is evaluated at compile time with arbitrary precision | |
| `x // 0` and `x % 0` return 0 | must prove the divisor isn't 0, except with `@wrapping` |
| `x / 0` is undefined | must prove the divisor isn't 0, even with `@wrapping` |
| `MIN // -1` and `MIN % -1` give different results in different contexts, or trap | must prove it can't happen, even with `@wrapping` |
| A shift by the bit width or more is undefined | must prove the shift is in range |
| `>>` on signed values is arithmetic | |
| Negative exponent on integers aborts | must prove the exponent isn't negative |
| Casts wrap modulo 2^bits (`UInt8(300) == 44`, `Int8(200) == -56`) | |
| An out-of-range literal wraps (`var b: Int8 = 300` is 44) | rejected, except with `@wrapping` |
| `abs(MIN)` is `MIN` | an overflow error, except with `@wrapping` |
| `range(a, b, 0)` is empty | |
| `range` over another integer type yields values of that type | |

## Lists, Spans and Arrays

| Mojo | mojo2verus |
|---|---|
| An out-of-range or negative index aborts | must prove the index is in bounds |
| `List` is not implicitly copyable. Use `.copy()` or `^` | |
| An unannotated `[1, 2, 3]` is an `Array[Int, 3]` | |
| A slice is a view that aliases the list. An invalid slice aborts | must prove the bounds |
| A span index is checked against the window, not the base list | |
| Mojo rejects using a span after the list is resized | |
| `unsafe_subspan` and `unsafe_get` are unchecked | must prove the bounds |
| `Span.reverse()` misorders spans of length 2, 5, 6, 9, 10, ... | rejected |
| `xs.index(v)` raises `ValueError` when `v` is missing | |
| `var [first, *mid, last] = xs` raises when the length does not fit. `mid` is a view | |

## Dict, Set, Optional, Variant

| Mojo | mojo2verus |
|---|---|
| Dict and Set iterate in insertion order. Reassigning a key keeps its position | |
| `d[k]` of a missing key raises `DictKeyError[K]` | |
| A dict literal with a repeated key keeps the last value | |
| `Optional.value()` on an empty Optional aborts | must prove it has a value |
| `opt[]` on an empty Optional raises `EmptyOptionalError` | |
| `v[T]` on a Variant aborts when `T` is not active | must prove `T` is active |
| Dict or Set keyed by a struct hashes before comparing | structs of integers and Bools can be verified. Other key types run but never verify |

## Strings

| Mojo | mojo2verus |
|---|---|
| `len(s)` and `s[a:b]` are compile errors. Use `byte_length()`, `count_codepoints()`, `s[byte=a:b]` | |
| `String` is implicitly copyable | |
| `==` compares bytes. `<` is lexicographic on unsigned bytes | |
| `find(t, start)` returns the byte offset or -1. An empty `t` gives 0 whatever `start` is | |
| `s[byte=a:b]` aborts unless both ends are codepoint boundaries | must prove they are |
| `strip` and `split()` use ASCII whitespace plus `\x1c`-`\x1e`, and return views | returns copies |
| `split(sep)` keeps empty parts. `split()` drops them | |
| `replace("", t)` inserts `t` before every character | must prove the pattern is not empty |
| `lower()` and `upper()` use full Unicode case mapping | only ASCII strings are modeled |
| `splitlines()` breaks at bytes 9-13, 0x1c-0x1e, U+0085, U+2028 and U+2029 | opaque to proofs |
| `for c in s` yields one slice per codepoint | |
| `hex`, `bin`, `oct` put the sign before the prefix (`-0x5`) | opaque to proofs |

## Functions, structs and errors

| Mojo | mojo2verus |
|---|---|
| A `ref` argument is read-only unless its origin is mutable | always read-only |
| `ref y = xs[3]` aliases the element, and `y` sees later writes to `xs[3]` | |
| A non-generic overload wins over a generic one. No implicit conversion wins over one | |
| `!=` needs `__ne__`, unless the struct conforms to `Equatable` | |
| `a += b` on a struct needs `__iadd__` | |
| `print(a, f(x))` evaluates every argument before printing | |
| An uncaught error in `main` prints to stderr and exits with status 1 | |
| `try` runs body, `else`, `finally`. There is one `except` clause | |
| `with` calls `__exit__()` on normal exit. On an error, `__exit__(e) -> Bool` suppresses it by returning True | |
| `assert` is a no-op at run time by default | must prove the condition |
| Unknown decorators are compile errors | `mojo2verus build` removes specs first |
| A capturing closure cannot be stored or returned | |
| `{var x}` captures are immutable. `{var x^}` moves `x` in | |
| `for ... else` over `range` or another register-passable iterator can skip the `else` when optimizing | rejected |
| A walrus in a `while` condition whose variable is read after the loop does not build | |

## Destruction

| Mojo | mojo2verus |
|---|---|
| A value is destroyed right after its last use | |
| Values dying at one point are destroyed in reverse declaration order | |
| The generated destructor destroys fields in declaration order | |
| `_ = x` counts as a use of `x` | |
| A `not Deinitable` value must be consumed by a `deinit self` method | used for ghost tokens |

mojo2verus rejects a value with a destructor if its last use is inside `try`, `with` or `match`, or if it's held in a List, Optional, tuple or pointer.

## Async and tasks

| Mojo | mojo2verus |
|---|---|
| Coroutines are lazy. The body runs at `await` | |
| A coroutine value is linear and must be awaited | |
| A raising `async` function does not compile | rejected |
| An `async` function with a large body, awaited from another one, does not compile | |
| Mojo does not check origins for coroutines or tasks. Two tasks can write the same list | tasks must not write the same data |
| A task that is never joined aborts at run time | tasks must be joined |
| A value borrowed by a task is destroyed after its last syntactic use, even while the task runs (MOCO-771) | borrowed values must be used after the join |
| `parallelize` is not in the 1.2 stdlib | use a loop of `TaskGroup.create_task` |

## SIMD

| Mojo | mojo2verus |
|---|---|
| The width must be a power of two. One argument splats | |
| Lane arithmetic has the scalar semantics, including wrapping and `// 0 == 0` | |
| `a == b` gives one Bool. Lane-wise comparisons are `a.eq(b)`, `.lt`, ... | |
| `v[i]` is not bounds-checked | must prove the index is in bounds |
| `vectorize[w](n, body)` calls `body[w]` below `align_down(n, w)`, then `body[1]` for the tail | |

## Memory

| Mojo | mojo2verus |
|---|---|
| `alloc(Layout[T](count=n))` returns a linear `Allocation` that must be deallocated | |
| Reading unwritten memory and out-of-bounds accesses are undefined | must prove they can't happen |
| Mojo's origin checker rejects use after `dealloc` | |
| Untracked pointers (`unsafe_leak`, `MutUntrackedOrigin`, bitcast views) have no checks | verified against a ghost heap |
| `unsafe_bitcast[UInt32]` reads 4 bytes little-endian | |
| `ArcPointer` copies share one value | |
| A recursive `OwnedPointer` or `ArcPointer` field does not compile | rejected |
| `@align`, `size_of`, `align_of` follow C layout | |

## Floats, reflection and the target

| Mojo | mojo2verus |
|---|---|
| Floats are IEEE-754 and print like Python's repr | opaque to proofs |
| Float `x // y` is `floor(x / y)`, including inf, nan and -0.0 | opaque to proofs |
| Float `%` matches neither `fmod` nor Python | rejected |
| `IsTriviallyCopyable/Movable/Deinitable[T]` is True for scalars, SIMD, Codepoint and arrays of them, and False for String, List, Dict and tuples | |
| `reflect[T].name()` prints `SIMD[DType.int, 1]` for Int and qualifies user structs by module | only scalars, Bool, String, List and structs are modeled |
| Target queries (`is_x86()`, `has_avx2()`, `has_accelerator()`, ...) are compile-time Bools of the host | read from the installed Mojo. Rejected if Mojo is missing |

## Verus constraints

Some of the generated Rust looks the way it does because of Verus.

| Verus | Generated Rust |
|---|---|
| No labeled blocks | `try` is a run-once loop with an error variable |
| Loops with `break` run under `loop_isolation(false)` | a plain `invariant` holds at the loop head, and facts at each `break` flow past the loop |
| `Vec` index assignment works through mutable references | `xs[i] = v` is emitted directly |
| Triggers cannot contain arithmetic (`r[p + k]`) | pointer facts are stated over (base, offset) pairs |
| `f64` and `f32` are uninterpreted | floats are opaque in proofs |
| A `type_invariant` struct cannot lend a field to a callee that may unwind | struct invariants are an explicit `wf()` |
| `core::mem::replace` is unsupported | `Variant.replace` only takes out trivially copyable values |
