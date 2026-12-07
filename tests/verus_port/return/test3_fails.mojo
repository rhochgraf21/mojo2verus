# verus-test: return.rs::test3_fails
# verus-expect: fail 1
# option exec_allows_no_decreases_clause -> @partial.
@partial
@requires(b)
@ensures(b)
def test_ret(b: Bool):
    while b or not b:
        return  # FAILS
