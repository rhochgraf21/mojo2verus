# verus-test: choose.rs::test1_fails2_tuple
# verus-expect: fail 1
# `choose|i: int, j: int| P` (a tuple) is `choose(Int, lambda i, j: P)`, destructured with `[0]`/`[1]`.
@spec
def f(i: int, j: int) -> Bool:
    return i <= j


@proof
def test_choose():
    var ij = ghost(choose(Int, lambda i, j: f(i, j)))
    prove(f(7, 8))
    prove(ij[0] == 7)  # FAILS
