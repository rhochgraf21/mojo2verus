# verus-test: assert_by_compute.rs::choose_spec_function_arguments
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
def g(x: int) -> int:
    return x


@spec
def c(a: int) -> int:
    return choose(int, lambda x: trigger(g(x)) == a)


@proof
@ensures(False)
def test():
    prove(c(5) == c(6), by=compute_only)
    prove(g(5) == 5)
    prove(g(6) == 6)
