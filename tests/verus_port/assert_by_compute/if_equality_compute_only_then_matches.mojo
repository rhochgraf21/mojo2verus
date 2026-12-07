# verus-test: assert_by_compute.rs::if_equality_compute_only_then_matches
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@proof
@ensures(False)
def test():
    var c = True
    prove((1 if c else 2) != (1 if c else 3), by=compute_only)
