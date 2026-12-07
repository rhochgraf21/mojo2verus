# verus-test: integers.rs::test1_fails
# verus-expect: fail 1
@spec
def add1_int(i: int) -> int:
    return i + 1


@proof
def test1(i: int, n: nat, u: UInt8):
    prove(add1_int(u) == UInt8(u + 1))
