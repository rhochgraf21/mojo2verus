# verus-test: return.rs::test1
# verus-expect: ok
@ensures(10 <= result)
@ensures(20 <= result)
def test_ret(b: Bool) -> UInt64:
    if b:
        return 20
    return 30
