# verus-test: return.rs::test1_fails1
# verus-expect: fail 1
@ensures(10 <= result)
@ensures(20 <= result)
def test_ret(b: Bool) -> UInt64:
    if b:
        return 10  # FAILS
    return 30
