# verus-test: return.rs::test3
# verus-expect: ok
# option exec_allows_no_decreases_clause -> @partial.
@partial
@requires(b)
@ensures(b)
def test_ret(b: Bool):
    while b or not b:
        invariant(b)
        return
