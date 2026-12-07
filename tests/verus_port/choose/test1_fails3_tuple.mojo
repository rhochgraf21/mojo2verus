# verus-test: choose.rs::test1_fails3_tuple
# verus-expect: fail 1
# `choose|i: int, j: int| P` (a tuple) is `choose(Int, lambda i, j: P)`, destructured with `[0]`/`[1]`.
@spec
def f(i: int, j: int) -> Bool:
    return i <= j


@proof
def test_choose_eq():
    var ij1 = ghost(choose(Int, lambda i, j: f(i, j) and (2 + 2 == 4)))
    var ij2 = ghost(choose(Int, lambda i, j: (2 + 2 == 4) and f(i, j)))
    # requires extensional equality
    prove(ij1[0] == ij2[0])  # FAILS
