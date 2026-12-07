# verus-test: basic.rs::test_assign
# verus-expect: fail 1
# exec fn with `int` params -> @proof def; `let` of int values -> ghost locals.
@proof
def test_assign(a: int, b: int):
    var c = ghost(a + b)
    prove(c == a + b)

    var d = ghost(False)
    prove(not d)

    prove(c < a + b)  # FAILS
