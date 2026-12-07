# verus-test: assert_by_compute.rs::const_generic_signed_boundaries
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `const N: i8` -> compile-time parameter `N: Int8`; `isize` -> `Int`.
@spec
def h[N: Int8]() -> Int8:
    return N


@spec
def wide[N: Int128]() -> Int128:
    return N


@spec
def pointer_sized[N: Int]() -> Int:
    return N


@proof
def test():
    prove(h[-1]() == -1, by=compute_only)
    prove(h[Int8.MIN]() == -128, by=compute_only)
    prove(wide[Int128.MIN]() == Int128.MIN, by=compute_only)
    prove(wide[Int128.MAX]() == Int128.MAX, by=compute_only)
    prove(pointer_sized[-1]() == -1, by=compute_only)
