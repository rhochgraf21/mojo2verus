# verus-test: basic.rs::test_assign_mut
# verus-expect: fail 1
# exec fn with `int` params -> @proof def; `let mut` of int values -> ghost locals.
@proof
def test_assign_mut(a: int, b: int):
    var c = ghost(a)
    c = ghost(c + b)
    prove(c == a + b)
    prove(c == a)  # FAILS
