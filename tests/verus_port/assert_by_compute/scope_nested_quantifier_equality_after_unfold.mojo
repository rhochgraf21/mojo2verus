# verus-test: assert_by_compute.rs::scope_nested_quantifier_equality_after_unfold
# verus-expect: ok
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
def test():
    prove(
        forall(int, lambda x: trigger(p(id(x), id(x))) and exists(int, lambda x: trigger(p(id(x), id(x)))))
        == forall(int, lambda y: trigger(p(y, y)) and exists(int, lambda z: trigger(p(z, z)))),
        by=compute_only,
    )
    prove(
        forall(int, lambda x: trigger(p(x, x)) and exists(int, lambda y: trigger(p(x, y))))
        == forall(int, lambda y: trigger(p(y, y)) and exists(int, lambda x: trigger(p(y, x)))),
        by=compute_only,
    )
