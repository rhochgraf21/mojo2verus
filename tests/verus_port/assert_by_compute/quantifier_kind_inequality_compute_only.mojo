# verus-test: assert_by_compute.rs::quantifier_kind_inequality_compute_only
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
def p(x: int) -> Bool:
    return x > 0


@proof
@ensures(False)
def test():
    var b = True
    prove(
        forall(int, lambda x: trigger(p(x)) or b) != exists(int, lambda x: trigger(p(x)) or b),
        by=compute_only,
    )  # FAILS
    prove(p(1))
