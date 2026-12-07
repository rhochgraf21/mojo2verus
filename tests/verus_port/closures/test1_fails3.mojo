# verus-test: closures.rs::test1_fails3
# verus-expect: fail 1
@spec
def specf(x: UInt32, f: def(UInt32) -> UInt32) -> UInt32:
    return f(f(x))


@proof
def test_specf(p: UInt32):
    var q: UInt32 = 3
    prove(specf(10, lambda (z: UInt32) -> UInt32: UInt32(z + 1 + p + q)) == 18 + 2 * p)  # FAILS
