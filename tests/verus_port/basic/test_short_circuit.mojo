# verus-test: basic.rs::test_short_circuit
# verus-expect: ok
# The Rust block `{ x = x + 1; b }` -> a call `bump_then(x, b)` with the same effect (Mojo has no block expressions).
@requires(x < 18446744073709551615)
@ensures(x == old(x) + 1)
@ensures(result == b)
def bump_then(mut x: UInt64, b: Bool) -> Bool:
    x = x + 1
    return b


def f1(a: Bool, b: Bool):
    var x: UInt64 = 0
    var y = a and b
    var z = a and bump_then(x, b)
    prove(y == z)
    prove((x == 1) == a)


def f2(a: Bool, b: Bool):
    var x: UInt64 = 0
    var y = a or b
    var z = a or bump_then(x, b)
    prove(y == z)
    prove((x == 1) == (not a))
