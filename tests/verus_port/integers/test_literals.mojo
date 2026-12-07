# verus-test: integers.rs::test_literals
# verus-expect: ok
# typed literals `255u8` -> `UInt8(255)` (in range, so the conversion is the identity).
@proof
def f():
    prove(UInt8(255) == UInt8(254) + 1)
    prove(Int8(-128) == Int8(-127) - 1)
    prove(Int8(127) == Int8(126) + 1)
    prove(UInt128(0xffff_ffff_ffff_ffff_ffff_ffff_ffff_ffff) == UInt128(0xffff_ffff_ffff_ffff_ffff_ffff_ffff_fffe) + 1)
    prove(Int128(-0x8000_0000_0000_0000_0000_0000_0000_0000) == Int128(-0x7fff_ffff_ffff_ffff_ffff_ffff_ffff_ffff) - 1)
    prove(Int128(0x7fff_ffff_ffff_ffff_ffff_ffff_ffff_ffff) == Int128(0x7fff_ffff_ffff_ffff_ffff_ffff_ffff_fffe) + 1)
