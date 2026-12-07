# verus-test: choose.rs::test1_tuple
# verus-expect: ok
# `choose|i: int, j: int| P` (a tuple) is `choose(Int, lambda i, j: P)`, destructured with `[0]`/`[1]`.
@spec
def f(i: int, j: int) -> Bool:
    return i <= j


@proof
def test_choose():
    var ij = ghost(choose(Int, lambda i, j: f(i, j)))
    prove(f(7, 8))
    prove(ij[0] <= ij[1])


@proof
def test_choose_eq():
    var ij1 = ghost(choose(Int, lambda i, j: f(i, j) and (1 + 1 == 2)))
    var ij2 = ghost(choose(Int, lambda i, j: f(i, j) and (2 + 2 == 4)))
    prove(ij1[0] == ij2[0])
    prove(ij1[1] == ij2[1])
