# verus-test: returns_postcondition.rs::returns_basic
# verus-expect: fail 6
# `returns e` (sugar for `ensures ret == e`) -> `@ensures(result == e)`; `(a + b) as u8` -> `UInt8(a + b)`.
@ensures(result == 20)
def test() -> UInt8:
    return 20


@proof
@ensures(result == 20)
def proof_test() -> UInt8:
    return UInt8(20)


def test2():
    var j = test()
    prove(j == 20)


@ensures(result == 20)  # FAILS
def test3() -> UInt8:
    return 19


@ensures(result == 20)
def test4() -> UInt8:
    return 19  # FAILS


@requires(a + b < 256)
@ensures(a + b < 257)
@ensures(result == UInt8(a + b))
def test5(a: UInt8, b: UInt8) -> UInt8:
    return a  # FAILS


@requires(a + b < 256)
@ensures(a + b < 250)
@ensures(result == UInt8(a + b))
def test6(a: UInt8, b: UInt8) -> UInt8:
    return a + b  # FAILS


@proof
@requires(a + b < 256)
@ensures(a + b < 257)
@ensures(result == UInt8(a + b))
def proof_test5(a: UInt8, b: UInt8) -> UInt8:
    return a  # FAILS


@proof
@requires(a + b < 256)
@ensures(a + b < 250)
@ensures(result == UInt8(a + b))
def proof_test6(a: UInt8, b: UInt8) -> UInt8:
    return UInt8(a + b)  # FAILS
