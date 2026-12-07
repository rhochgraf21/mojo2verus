# verus-test: basic.rs::test_bitwise_bool_ops
# verus-expect: ok
# The Rust block `({ side_tester = k; b })` -> a call `set_then(side_tester, k, b)` with the same effect.
@ensures(s == k)
@ensures(result == b)
def set_then(mut s: Int, k: Int, b: Bool) -> Bool:
    s = k
    return b


def test_or(a: Bool, b: Bool):
    var x = a | b
    prove(iff(x, a or b))

    var y = a
    y |= b
    prove(iff(y, a or b))


def test_and(a: Bool, b: Bool):
    var x = a & b
    prove(iff(x, a and b))

    var y = a
    y &= b
    prove(iff(y, a and b))


def test_or_with_side_effect(a: Bool, b: Bool):
    var side_tester = 0

    var x = a | set_then(side_tester, 1, b)
    prove(iff(x, a or b))
    prove(side_tester == 1)

    var y = a
    y |= set_then(side_tester, 2, b)
    prove(iff(y, a or b))
    prove(side_tester == 2)


def test_and_with_side_effect(a: Bool, b: Bool):
    var side_tester = 0

    var x = a & set_then(side_tester, 1, b)
    prove(iff(x, a and b))
    prove(side_tester == 1)

    var y = a
    y &= set_then(side_tester, 2, b)
    prove(iff(y, a and b))
    prove(side_tester == 2)
