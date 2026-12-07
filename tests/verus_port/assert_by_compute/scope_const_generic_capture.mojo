# verus-test: assert_by_compute.rs::scope_const_generic_capture
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `const N: u64` -> compile-time parameter `N: UInt64`.
@spec
def h[N: UInt64, M: UInt64]() -> int:
    return M


@proof
def test[N: UInt64]():
    prove(h[5, N]() == 5, by=compute_only)
