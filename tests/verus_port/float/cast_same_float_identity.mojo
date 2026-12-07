# verus-test: float.rs::cast_same_float_identity
# verus-expect: ok
# Floats are opaque to mojo2verus proofs and floats may not appear in specs, so Verus's spec `x == y`
# is the Mojo IEEE `==` computed into a Bool that is then `assert`ed (floats may not appear in `assert`/`prove` conditions).
# Verus's spec `==` is bit-pattern equality; Mojo's `==` is IEEE (false for NaN), so this cannot verify.
def test_f64_identity(f: Float64):
    var g: Float64 = Float64(f)
    var same = f == g
    assert same  # Same-type cast is identity
