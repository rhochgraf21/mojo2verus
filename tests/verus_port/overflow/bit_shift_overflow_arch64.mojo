# verus-test: overflow.rs::bit_shift_overflow_arch64
# verus-expect: fail 1
# `global size_of usize == 8` -> Mojo's UInt is 64-bit.
def test_usize_overflow():
    var x: UInt = 0
    var y: UInt = 64

    var z = x << y  # FAILS


def test_usize_overflow2():
    var x: UInt = 0
    var y: UInt = 63

    var z = x << y
