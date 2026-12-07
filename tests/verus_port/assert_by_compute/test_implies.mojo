# verus-test: assert_by_compute.rs::test_implies
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
def test_implies(u: Int8):
    prove(implies(u < 100, True), by=compute)
