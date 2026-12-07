# verus-test: return.rs::test1_fails2
# verus-expect: fail 1
@ensures(10 <= result)
@ensures(20 <= result)  # FAILS
def test_ret(b: Bool) -> UInt64:
    if b:
        return 20
    return 10
