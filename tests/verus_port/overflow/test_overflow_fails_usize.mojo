# verus-test: overflow.rs::test_overflow_fails_usize
# verus-expect: fail 1
def test(a: UInt) -> UInt:
    var b = a + 1  # FAILS
    return b
