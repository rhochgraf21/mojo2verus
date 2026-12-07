# verus-test: integers.rs::test2_fails
# verus-expect: fail 1
# `(256 as int) as u8` -> `UInt8(256)`.
@proof
def test1(i: int, n: nat, u: UInt8):
    prove(implies(u < 256, u < UInt8(256)))  # FAILS, because 256 is a u8 in u < 256
