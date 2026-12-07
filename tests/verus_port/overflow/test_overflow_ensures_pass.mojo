# verus-test: overflow.rs::test_overflow_ensures_pass
# verus-expect: ok
@requires(a < 30)
@ensures(result == a + 1)
def test(a: UInt) -> UInt:
    var b = a + 1
    return b
