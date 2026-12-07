# verus-test: float.rs::cast_nondeterministic_fail
# verus-expect: fail 1
# Floats are opaque to mojo2verus proofs and floats may not appear in specs, so Verus's spec `x == y`
# is the Mojo IEEE `==` computed into a Bool that is then `assert`ed (floats may not appear in `assert`/`prove` conditions).
def test_nondeterministic(n: Int32):
    var x: Float64 = Float64(n)
    var y: Float64 = Float64(n)
    var same = x == y
    assert same  # FAILS
