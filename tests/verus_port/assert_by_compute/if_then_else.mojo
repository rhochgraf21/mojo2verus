# verus-test: assert_by_compute.rs::if_then_else
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@proof
def test():
    prove(9 == (9 if 7 > 3 else 5), by=compute_only)
    prove(True if True else False, by=compute_only)
    prove(False if not True else True, by=compute_only)
    prove(True if not not True else False, by=compute_only)
    prove(9 == (7 + 2 if (7 + 7 * 2 > 20) else 22 - 5 + 10 * 10), by=compute_only)
