# verus-test: float.rs::f32_assign_ops
# verus-expect: fail 4
# Partial port: only the `*_determinism_fails` functions. The other functions assert vstd's
# `add_ensures(a, b, x)` etc., float specs with no Mojo counterpart (floats are opaque); they verify in
# Verus, so the expected error count is unchanged. Floats are opaque to mojo2verus proofs and floats may not appear in specs, so Verus's spec `x == y` is the Mojo IEEE `==` computed into a Bool that is then `assert`ed (floats may not appear in `assert`/`prove` conditions).
def test_add_determinism_fails(a: Float32, b: Float32):
    var x = a
    x += b
    var y = a
    y += b
    var same = x == y
    assert same  # FAILS


def test_sub_determinism_fails(a: Float32, b: Float32):
    var x = a
    x -= b
    var y = a
    y -= b
    var same = x == y
    assert same  # FAILS


def test_mul_determinism_fails(a: Float32, b: Float32):
    var x = a
    x *= b
    var y = a
    y *= b
    var same = x == y
    assert same  # FAILS


def test_div_determinism_fails(a: Float32, b: Float32):
    var x = a
    x /= b
    var y = a
    y /= b
    var same = x == y
    assert same  # FAILS
