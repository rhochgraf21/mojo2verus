# verus-test: basic.rs::test_ret2
# verus-expect: fail 1
# proof_note attribute dropped.
@proof
@requires(a <= b)
@ensures(result <= a + b)
@ensures(result <= a + a)  # FAILS
@ensures(result <= b + b)
def test_ret(a: int, b: int) -> int:
    return a + b


@proof
@requires(a <= b)
@ensures(result <= a + b)
@ensures(result <= a + a)
@ensures(result <= b + b)
def test_ret2(a: int, b: int) -> int:
    var x = ghost(test_ret(a, a))
    x = ghost(test_ret(x, x))
    prove(x <= 4 * a)
    x = ghost(test_ret(b, b))
    x = ghost(test_ret(x, x))
    prove(x <= 4 * b)
    x = ghost(test_ret(a + 1, a + 2))
    x = ghost(test_ret(x + 3, x + 4))
    prove(x <= 4 * a + 4 + 6)
    x = ghost(test_ret(a, b))
    return x
