# verus-test: assert_by_compute.rs::if_equality_branches_agree
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@proof
def test(c: Bool):
    prove((1 if c else 2) == (1 if c else 2), by=compute_only)
    prove((1 if c else 2) != (3 if c else 4), by=compute_only)
