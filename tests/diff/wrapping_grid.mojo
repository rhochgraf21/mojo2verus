# check-flags: --wrapping
# Every function wraps (file-wide `check --wrapping`); compared against `mojo run`. (`MIN // -1` and
# `MIN % -1` are left out: Mojo's results vary with the surrounding code, so they are proof obligations.)
@requires(not (a == Int8.MIN and b == -1))
def grid_i8(a: Int8, b: Int8):
    print(a + b, a - b, a * b, a // b, a % b, -a)


def grid_u8(a: UInt8, b: UInt8):
    print(a + b, a - b, a * b, a // b, a % b)


@requires(not (a == Int.MIN and b == -1))
def grid_int(a: Int, b: Int):
    print(a + b, a - b, a * b, a // b, a % b, -a)


def grid_u64(a: UInt64, b: UInt64):
    print(a + b, a - b, a * b, a // b, a % b)


@requires(not (a == Int128.MIN and b == -1))
def grid_i128(a: Int128, b: Int128):
    print(a + b, a - b, a * b, a // b, a % b, -a)


def grid_u128(a: UInt128, b: UInt128):
    print(a + b, a - b, a * b, a // b, a % b)


def main():
    grid_i8(100, 100)
    grid_i8(-128, 1)
    grid_i8(-7, 0)
    grid_i8(-7, 2)
    grid_u8(200, 200)
    grid_u8(3, 5)
    grid_u8(9, 0)
    grid_int(Int.MAX, 1)
    grid_int(Int.MIN, 2)
    grid_int(Int.MIN, 0)
    grid_int(-9, 4)
    grid_u64(UInt64.MAX, UInt64.MAX)
    grid_u64(0, 1)
    grid_i128(Int128.MAX, 2)
    grid_i128(Int128.MIN, 3)
    grid_u128(UInt128.MAX, 3)
    var acc: UInt32 = 1
    for i in range(40):
        acc = acc * 3 + UInt32(i)
    print(acc)
