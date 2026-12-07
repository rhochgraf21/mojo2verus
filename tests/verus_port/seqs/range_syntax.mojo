# verus-test: seqs.rs::range_syntax
# verus-expect: ok
# Spec `Seq` range slicing: `s[a..b]` is `s[a:b]`, `s[a..]` is `s[a:]`, `s[..b]` is `s[:b]`, `s[..]` is
# `s[:]`; Mojo has no inclusive slices, so `..=b` is `:b + 1`. The second block's mixed integer types
# (`10u32`, `20nat`, `19u8`, `10i64..20u16`, `10i128..=19int`) are typed Mojo literals (spec arithmetic is
# mathematical, so `UInt8(19) + 1 == 20`).
@proof
def test(s: List[Bool]):
    prove(s[:] == s)
    prove(s[10:] == s[10 : len(s)])
    prove(s[:20] == s[0:20])
    prove(s[: 19 + 1] == s[0:20])
    prove(s[10:20] == s[10:20])
    prove(s[10 : 19 + 1] == s[10:20])

    prove(s[:] == s)
    prove(s[UInt32(10) :] == s[10 : len(s)])
    prove(s[: UInt(20)] == s[0:20])
    prove(s[: UInt8(19) + 1] == s[0:20])
    prove(s[Int64(10) : UInt16(20)] == s[10:20])
    prove(s[Int128(10) : 19 + 1] == s[10:20])
