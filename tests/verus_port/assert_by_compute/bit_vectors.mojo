# verus-test: assert_by_compute.rs::bit_vectors
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# Rust `!` on integers -> `~`; `const` -> module-level `comptime`; `sub(0i32, 1)` -> `Int32(-1)`.
comptime one32: UInt32 = 1
comptime two32: UInt32 = 2
comptime two_to_31: UInt32 = 0x8000_0000
comptime one64: UInt64 = 1
comptime two64: UInt64 = 2


@spec
@decreases(amt)
def shifter(x: UInt64, amt: UInt) -> UInt64:
    if amt == 0:
        return x
    else:
        return shifter(x << 1, amt - 1)


def test(x: UInt64):
    prove(~Int32(-1) == 0, by=compute_only)
    prove(~Int32(-2) == 1, by=compute_only)
    prove(~one32 == 0xFFFF_FFFE, by=compute_only)
    prove(~two32 == 0xFFFF_FFFD, by=compute_only)
    prove(~one64 == 0xFFFF_FFFF_FFFF_FFFE, by=compute_only)
    prove(~two64 == 0xFFFF_FFFF_FFFF_FFFD, by=compute_only)
    prove(one32 ^ two32 == 3, by=compute_only)
    prove(two32 ^ one32 == 3, by=compute_only)
    prove(one32 & two32 == 0, by=compute_only)
    prove(one32 | two32 == 3, by=compute_only)
    prove(one32 << 3 == 8, by=compute_only)
    prove(two32 << 3 == 16, by=compute_only)
    prove(one32 >> 1 == 0, by=compute_only)
    prove(two32 >> 1 == 1, by=compute_only)
    prove(two32 >> 2 == 0, by=compute_only)
    prove(two_to_31 >> 1 == 0x4000_0000, by=compute_only)
    prove(two_to_31 << 1 == 0, by=compute_only)
    prove(Int32(-1) << 3 == -8, by=compute_only)
    prove(x ^ x == 0, by=compute_only)
    prove(x & x == x, by=compute_only)
    prove(0 & x == 0, by=compute_only)
    prove(x & 0 == 0, by=compute_only)
    prove(0 | x == x, by=compute_only)
    prove(x | 0 == x, by=compute_only)
    prove(x | x == x, by=compute_only)
    prove(shifter(1, 10) == 1024, by=compute_only)
