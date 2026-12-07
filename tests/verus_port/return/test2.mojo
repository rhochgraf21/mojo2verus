# verus-test: return.rs::test2
# verus-expect: ok
@ensures(True)
def test_ret(b: Bool):
    if b:
        return
