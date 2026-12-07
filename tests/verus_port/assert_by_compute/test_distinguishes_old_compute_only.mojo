# verus-test: assert_by_compute.rs::test_distinguishes_old_compute_only
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `&mut u64` -> `mut a: UInt64`; `*old(a)` -> `old(a)`.
def test(mut a: UInt64):
    a = 5
    prove(old(a) == a, by=compute_only)
