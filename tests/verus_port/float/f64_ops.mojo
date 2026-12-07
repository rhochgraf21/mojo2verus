# verus-test: float.rs::f64_ops
# verus-expect: fail 10
# Partial port: only the `*_determinism_fails` functions. The other functions assert vstd's
# `add_ensures(a, b, x)` etc., float specs with no Mojo counterpart (floats are opaque); they verify in
# Verus, so the expected error count is unchanged. Floats are opaque to mojo2verus proofs and floats may not appear in specs, so Verus's spec `x == y` is the Mojo IEEE `==` computed into a Bool that is then `assert`ed (floats may not appear in `assert`/`prove` conditions).
def test_add_determinism_fails(a: Float64, b: Float64):
    var x = a + b
    var y = a + b
    var same = x == y
    assert same  # FAILS


def test_sub_determinism_fails(a: Float64, b: Float64):
    var x = a - b
    var y = a - b
    var same = x == y
    assert same  # FAILS


def test_mul_determinism_fails(a: Float64, b: Float64):
    var x = a * b
    var y = a * b
    var same = x == y
    assert same  # FAILS


def test_div_determinism_fails(a: Float64, b: Float64):
    var x = a / b
    var y = a / b
    var same = x == y
    assert same  # FAILS


def test_eq_determinism_fails(a: Float64, b: Float64):
    var x = a == b
    var y = a == b
    var same = x == y
    assert same  # FAILS


def test_ne_determinism_fails(a: Float64, b: Float64):
    var x = a != b
    var y = a != b
    var same = x == y
    assert same  # FAILS


def test_le_determinism_fails(a: Float64, b: Float64):
    var x = a <= b
    var y = a <= b
    var same = x == y
    assert same  # FAILS


def test_lt_determinism_fails(a: Float64, b: Float64):
    var x = a < b
    var y = a < b
    var same = x == y
    assert same  # FAILS


def test_ge_determinism_fails(a: Float64, b: Float64):
    var x = a >= b
    var y = a >= b
    var same = x == y
    assert same  # FAILS


def test_gt_determinism_fails(a: Float64, b: Float64):
    var x = a > b
    var y = a > b
    var same = x == y
    assert same  # FAILS
