# verus-test: overflow.rs::test_overflow_fails_1
# verus-expect: fail 1
def test(a: UInt64):
    var j = a
    j = j + 2  # FAILS
