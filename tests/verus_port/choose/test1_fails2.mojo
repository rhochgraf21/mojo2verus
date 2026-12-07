# verus-test: choose.rs::test1_fails2
# verus-expect: fail 1
# `let i = choose|i: int| P` in a proof fn is `var i = ghost(choose(Int, lambda i: P))` (choose mirrors forall/exists).
@spec
def f(i: int) -> Bool:
    return 5 <= i


@proof
def test_choose():
    var i = ghost(choose(Int, lambda i: f(i)))
    prove(f(7))
    prove(i == 7)  # FAILS
