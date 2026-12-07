# verus-test: assert_by_compute.rs::quantifier_exists_body_inequality_compute_only
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
def p(x: int) -> Bool:
    return x > 0


@proof
@ensures(False)
def test():
    prove(
        exists(int, lambda x: True if trigger(p(x)) else False)
        != exists(int, lambda x: False if trigger(p(x)) else True),
        by=compute_only,
    )  # FAILS
    prove(True if p(1) else False)
    prove(False if p(0) else True)
