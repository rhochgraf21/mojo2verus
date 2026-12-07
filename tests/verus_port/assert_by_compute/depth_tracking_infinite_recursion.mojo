# verus-test: assert_by_compute.rs::depth_tracking_infinite_recursion
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# Verus reports a single interpreter error ("assert_by_compute exceeded maximum recursion depth"), not a
# verification failure on a FAILS line, so it is recorded as a rejection.
@spec
@decreases(n)
def infinite_recursion(n: int) -> nat:
    return infinite_recursion(1)


@proof
def test_depth_limit():
    prove(infinite_recursion(42) >= 0, by=compute)
