# verus-test: return.rs::test2_fails
# verus-expect: fail 1
@requires(b)
@ensures(False)
def test_ret(b: Bool):
    if b:
        return  # FAILS
