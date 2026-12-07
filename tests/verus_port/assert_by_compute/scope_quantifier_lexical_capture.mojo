# verus-test: assert_by_compute.rs::scope_quantifier_lexical_capture
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
def g(x: int) -> int:
    return x


@spec
def f(y: int) -> Bool:
    return exists(int, lambda x: trigger(g(x)) == x and x != y)


@proof
def test(x: int):
    prove(g(x + 1) == x + 1)
    prove(f(x), by=compute)
