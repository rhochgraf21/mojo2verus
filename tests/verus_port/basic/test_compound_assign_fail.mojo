# verus-test: basic.rs::test_compound_assign_fail
# verus-expect: fail 4
# Rust `/` on unsigned ints -> Mojo `//`.
def test1(mut x: UInt32, y: UInt32):
    x //= y  # FAILS


def test2(x: Int8):
    var x2 = x
    x2 += 1  # FAILS


def test3a():
    var x: UInt8 = 200
    x = x + 100  # FAILS
    prove(x < 256)


def test3b():
    var x: UInt8 = 200
    x += 100  # FAILS
    prove(x < 256)
