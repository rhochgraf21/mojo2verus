# verus-test: choose.rs::test1_fails3
# verus-expect: fail 1
# `let i = choose|i: int| P` in a proof fn is `var i = ghost(choose(Int, lambda i: P))` (choose mirrors forall/exists).
@spec
def f(i: int) -> Bool:
    return 5 <= i


@proof
def test_choose_eq():
    var i1 = ghost(choose(Int, lambda i: f(i) and (2 + 2 == 4)))
    var i2 = ghost(choose(Int, lambda i: (2 + 2 == 4) and f(i)))
    # requires extensional equality
    prove(i1 == i2)  # FAILS
