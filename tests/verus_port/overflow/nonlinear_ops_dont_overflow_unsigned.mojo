# verus-test: overflow.rs::nonlinear_ops_dont_overflow_unsigned
# verus-expect: fail 1
# `as nat` / `as int` casts are implicit (spec arithmetic is mathematical); Rust `/` -> `//`
# (Verus's int `/` and `%` agree with Mojo's floor ops on non-negative operands).
def test_mul(x: UInt16, y: UInt16):
    prove(x * y == x * y)


@requires(b != 0)
def test_div(a: UInt32, b: UInt32):
    var x = a // b
    prove(x == a // b)


@requires(b != 0)
def test_mod(a: UInt32, b: UInt32):
    var x = a % b
    prove(x == a % b)


# Make sure axiom about % properly accounts for 0:
@proof
def test_mod_by_0(a: UInt32, b: UInt32):
    prove(a % 0 < 0)  # FAILS
