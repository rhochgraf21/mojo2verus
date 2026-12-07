# verus-test: assert_by_compute.rs::depth_tracking_deep_but_finite
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
@decreases(n)
def count_down(n: nat) -> nat:
    if n == 0:
        return 0
    else:
        return count_down(n - 1)


@proof
def test_deep_recursion():
    prove(count_down(50) == 0, by=compute)
