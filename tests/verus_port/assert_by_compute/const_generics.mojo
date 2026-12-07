# verus-test: assert_by_compute.rs::const_generics
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `const N: usize` -> compile-time parameter `N: UInt`; `[u8; N]` -> `Array[UInt8, N]` (its
# size parameter is an `Int`, so `len_of` takes `N: Int`).
@spec
def f[N: UInt]() -> int:
    return N


@spec
def g[N: UInt]() -> int:
    return N * 2


@spec
def times_two_plus_one[N: UInt]() -> int:
    return g[N]() + 1


@spec
def len_of[N: Int](a: Array[UInt8, N]) -> int:
    return N


@spec
def signed[N: Int32]() -> int:
    return N


@spec
def flag[B: Bool]() -> Bool:
    return B


@proof
def test(x: Array[UInt8, 4]):
    prove(f[3]() == 3, by=compute_only)
    prove(f[3]() + f[4]() == 7, by=compute_only)
    prove(times_two_plus_one[3]() == 7, by=compute_only)
    prove(len_of[4](x) == 4, by=compute_only)
    prove(signed[3]() == 3, by=compute_only)
    prove(flag[True](), by=compute_only)
    prove(not flag[False](), by=compute_only)


@proof
def symbolic[N: UInt]():
    prove(f[N]() == N, by=compute_only)
