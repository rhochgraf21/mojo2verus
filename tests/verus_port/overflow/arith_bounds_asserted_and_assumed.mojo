# verus-test: overflow.rs::arith_bounds_asserted_and_assumed
# verus-expect: fail 1
def test(a: UInt64, b: UInt64):
    var z = a + b  # FAILS
    var y = a + b
