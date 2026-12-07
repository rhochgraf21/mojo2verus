# verus-test: choose.rs::test1
# verus-expect: ok
# `let i = choose|i: int| P` in a proof fn is `var i = ghost(choose(Int, lambda i: P))` (choose mirrors forall/exists).
@spec
def f(i: int) -> Bool:
    return 5 <= i


@proof
def test_choose():
    var i = ghost(choose(Int, lambda i: f(i)))
    prove(f(7))
    prove(5 <= i)


@proof
def test_choose_inference():
    var i = ghost(choose(Int, lambda i: f(i)))
    prove(f(7))
    prove(5 <= i)


@proof
def test_choose_eq():
    var i1 = ghost(choose(Int, lambda i: f(i) and (1 + 1 == 2)))
    var i2 = ghost(choose(Int, lambda i: f(i) and (2 + 2 == 4)))
    prove(i1 == i2)
