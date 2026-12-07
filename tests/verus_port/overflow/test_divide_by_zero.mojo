# verus-test: overflow.rs::test_divide_by_zero
# verus-expect: fail 2
# Rust `/` on unsigned ints -> Mojo `//`.
@requires(b != 0)
def ok(a: UInt8, b: UInt8):
    var x = a // b
    var y = a % b


def fail1(a: UInt8, b: UInt8):
    var x = a // b  # FAILS


def fail2(a: UInt8, b: UInt8):
    var y = a % b  # FAILS
