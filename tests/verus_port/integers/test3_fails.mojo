# verus-test: integers.rs::test3_fails
# verus-expect: fail 1
# int `/` by a positive divisor: Euclidean (Verus) == floor (Mojo `//`).
@proof
def test1(i: int, n: nat, u: UInt8):
    prove(i // 2 <= n)  # FAILS
