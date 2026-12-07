# verus-test: overflow.rs::bit_shift_overflow
# verus-expect: fail 5
# usize -> UInt (64-bit); `usize::BITS` -> 64.
def test_overflow_right_shift():
    var x: UInt16 = 0
    var y: UInt16 = 16

    var z = x >> y  # FAILS


def test_overflow_right_shift2():
    var x: UInt16 = 0
    var y: UInt16 = 17

    var z = x >> y  # FAILS


def test_overflow_right_shift3():
    var x: UInt16 = 0
    var y: UInt16 = 15

    # this one is ok
    var z = x >> y


def test_overflow_left_arg_doesnt_matter():
    var x: UInt16 = 16
    var y: UInt16 = 5

    # this one is ok
    var z = x >> y


def test_overflow_left_shift():
    var x: UInt16 = 0
    var y: UInt16 = 16

    var z = x << y  # FAILS


def test_usize_overflow():
    var x: UInt = 0
    var y: UInt = 32

    var z = x << y  # FAILS (on a 32-bit usize; Mojo's UInt is 64-bit, so this is ok here)


def test_usize_overflow2():
    var x: UInt = 0
    var y: UInt = 64

    var z = x << y  # FAILS


def test_usize_overflow3():
    var x: UInt = 0
    var y: UInt = 63

    # this is ok
    var z = x << y
