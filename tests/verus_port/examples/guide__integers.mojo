# verus-test: examples/guide/integers.rs
# verus-expect: ok
# Spec blocks with `let` bindings (`assert({ let i: int = 2; ... })`) are inlined. Mojo has no
# chained comparisons; `a < b < c` is `a < b and b < c`.
def test_u8(u: UInt8):
    prove(0 <= u and u < 256)


def test_consts():
    var u: UInt8 = 1
    prove(0 <= u and u < 2 and 2 < 3 and 3 < 4)


def test_consts_infer():
    var u: UInt8 = 1
    prove(0 <= u and u < 2 and 2 < 3 and 3 < 4)


def test_consts_large():
    prove(0x10000000000000000000000000000000000000000000000000000000000000000 + 0x10000000000000000000000000000000000000000000000000000000000000000 == 2 * 0x10000000000000000000000000000000000000000000000000000000000000000)


def test_coerce():
    var u: UInt8 = 1
    prove(u == u and u == u)


def test_sum2(x: UInt8, y: UInt8):
    prove(0 <= x + y and x + y < 511)


@requires(x + y < 256)
def test_sum3(x: UInt8, y: UInt8):
    var sum1: UInt8 = x + y


def test_sum_mixed(x: UInt8, y: UInt16):
    prove(x + y >= y)
    prove(x - y <= x)


def main():
    pass
