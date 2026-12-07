# verus-test: assert_by_compute.rs::fn_calls_good
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# The block expression `{ let x = 22; let z = g(x); !!!z }` -> ghost locals before the `prove`.
@spec
def f(x: int, y: int) -> Bool:
    return x == y


@spec
def g(x: int) -> Bool:
    return f(3, x)


@spec
@decreases(x)
def sum(x: nat) -> nat:
    if x == 0:
        return 0
    else:
        return 1 + sum(x - 1)


@spec
@trusted
def f_no_body(x: nat) -> nat:
    ...


@spec
@trusted
def g_no_body(x: nat) -> nat:
    ...


def test():
    prove(sum(20) == 20, by=compute_only)
    prove(sum(10) == 10, by=compute_only)
    prove(sum(0) == 0, by=compute_only)
    var x = ghost(22)
    var z = ghost(g(x))
    prove(not not not z, by=compute_only)
    prove(f_no_body(5) == f_no_body(5), by=compute_only)
