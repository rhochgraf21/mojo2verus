# verus-test: assert_by_compute.rs::arith
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# Verus's `int` `/`/`%` are Euclidean, the DSL's `//`/`%` floor; they agree for positive divisors, so the
# positive-divisor lines are ported and the 8 negative-divisor lines are omitted (no Euclidean operator).
@proof
def test(x: int):
    prove((7 + 7 * 2 > 20) and (22 - 5 <= 10 * 10), by=compute_only)
    prove(x + 0 == x, by=compute_only)
    prove(0 + x == x, by=compute_only)
    prove(x - 0 == x, by=compute_only)
    prove(x * 1 == x, by=compute_only)
    prove(1 * x == x, by=compute_only)
    prove(x * 0 == 0, by=compute_only)
    prove(0 * x == 0, by=compute_only)
    prove(x - x == 0, by=compute_only)
    prove(x // 1 == x, by=compute_only)
    prove(x % 1 == 0, by=compute_only)

    prove(8 // 3 == 2, by=compute_only)
    prove(-8 // 3 == -3, by=compute_only)
    prove(1 // 2 == 0, by=compute_only)
    prove(-1 // 2 == -1, by=compute_only)

    prove(8 % 3 == 2, by=compute_only)
    prove(-8 % 3 == 1, by=compute_only)
    prove(1 % 2 == 1, by=compute_only)
    prove(-1 % 2 == 1, by=compute_only)
