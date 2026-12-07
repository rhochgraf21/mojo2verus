# verus-test: bitvector.rs::test_normal_solver
# verus-expect: fail 5
# `test_bounds` takes an `int` parameter, so it is a @proof function (ghost parameters; only assertions).
# Verus's chained `0 <= e < c` is written `0 <= e and e < c` (Python-style chains would also work).
def test_unsigned(x: UInt16, y: UInt16):
    prove((x | y) == (UInt32(x) | UInt32(y)))
    prove((x & y) == (UInt32(x) & UInt32(y)))
    prove((x ^ y) == (UInt32(x) ^ UInt32(y)))

    prove((x | y) == (Int64(x) | Int64(y)))
    prove((x & y) == (Int64(x) & Int64(y)))
    prove((x ^ y) == (Int64(x) ^ Int64(y)))


def test_signed(x: Int16, y: Int16):
    prove((x | y) == (Int32(x) | Int32(y)))
    prove((x & y) == (Int32(x) & Int32(y)))
    prove((x ^ y) == (Int32(x) ^ Int32(y)))


def test_signed_fail(x: Int16, y: Int16):
    prove((x | y) == (UInt32(x) | UInt32(y)))  # FAILS


def test_signed_fail2(x: Int16, y: Int16):
    prove((x & y) == (UInt32(x) & UInt32(y)))  # FAILS


def test_signed_not(x: Int16):
    prove(~x == ~Int32(x))


def test_unsigned_not(x: UInt16):
    prove(~x == ~UInt32(x))  # FAILS


def test_shr(x: UInt16, y: UInt16):
    prove(x >> 2 == UInt32(x) >> 2)
    prove(x >> y == x >> UInt32(y))


def test_shl(x: UInt16):
    prove(x << 2 == UInt32(x) << 2)  # FAILS


def test_shl2(x: UInt16, y: UInt16):
    prove(x >> y == x >> UInt32(y))


def test_shr_signed(x: Int16, y: UInt16):
    prove(x >> 2 == Int32(x) >> 2)
    prove(x >> y == x >> UInt32(y))


def test_shl_signed(x: Int16):
    prove(x << 2 == Int32(x) << 2)  # FAILS


def test_shl2_signed(x: Int16, y: UInt16):
    prove(x >> y == x >> UInt32(y))


@proof
def test_bounds(x: UInt16, y: UInt16, z: UInt32, w: int):
    prove(0 <= (x | y) and (x | y) < 0x10000)
    prove(0 <= (x & y) and (x & y) < 0x10000)
    prove(0 <= (x ^ y) and (x ^ y) < 0x10000)
    prove(0 <= (x >> y) and (x >> y) < 0x10000)
    prove(0 <= (x << y) and (x << y) < 0x10000)

    prove(0 <= (x >> z) and (x >> z) < 0x10000)
    prove(0 <= (x << z) and (x << z) < 0x10000)

    prove(0 <= (x >> w) and (x >> w) < 0x10000)
    prove(0 <= (x << w) and (x << w) < 0x10000)
