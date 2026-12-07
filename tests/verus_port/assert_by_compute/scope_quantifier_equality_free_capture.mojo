# verus-test: assert_by_compute.rs::scope_quantifier_equality_free_capture
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
@trusted
def p(x: int, y: int) -> Bool:
    ...


@spec
def id(x: int) -> int:
    return x


@proof
def test(x: int):
    prove(forall(int, lambda y: trigger(p(id(y), x))) == forall(int, lambda x: trigger(p(x, x))), by=compute_only)
