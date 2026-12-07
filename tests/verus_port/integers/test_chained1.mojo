# verus-test: integers.rs::test_chained1
# verus-expect: fail 1
@proof
def test1(n: nat):
    prove(n == n + 0 == 0 + n)
    prove(2 == 1 + 1 == 3 - 1 < 4)
    prove(n == n * 1 == n * 1 == 1 * n)
    prove(1 + n == n + 1 == 1)  # FAILS
