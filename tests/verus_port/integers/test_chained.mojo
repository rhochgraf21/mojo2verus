# verus-test: integers.rs::test_chained
# verus-expect: fail 1
@proof
def test1(n: nat):
    prove(0 <= n < n + 1 < n + 2)
    prove(0 <= n + 1 < n < n + 2)  # FAILS
