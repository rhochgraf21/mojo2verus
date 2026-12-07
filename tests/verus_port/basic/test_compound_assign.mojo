# verus-test: basic.rs::test_compound_assign
# verus-expect: ok
# Rust `/` on unsigned ints -> Mojo `//` (same for non-negative values). u8 ghost locals of proof fns
# -> ghost values; `(e) as u8` -> `UInt8(e)`.
def test1(mut y: UInt32):
    var x: Int32 = 1
    x += 2
    prove(x == 3)
    y //= 2
    prove(y == old(y) // 2)


@proof
def test2a():
    var x = ghost(UInt8(200))
    x = ghost(UInt8(x + 100))
    prove(x < 256)


@proof
def test2b():
    var x = ghost(UInt8(200))
    x += 100
    prove(x < 256)


def test3a():
    var x: UInt8 = 200
    x = x // (x + 1)
    prove(x < 256)


def test3b():
    var x: UInt8 = 200
    x //= (x + 1)
    prove(x < 256)
