# verus-test: assert_by_compute.rs::scope_quantifier_equality_after_unfold
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
@trusted
def p(x: int) -> Bool:
    ...


@spec
def id(x: int) -> int:
    return x


@proof
def test():
    prove(forall(int, lambda x: trigger(p(id(x)))) == forall(int, lambda x: trigger(p(x))), by=compute_only)
