# verus-test: slices.rs::test_slice_index_mut_ranges_fails
# verus-expect: fail 2
# `&mut s[a..b]` is `var sub = s[a:b]` (a mutable Span aliasing `s`).
def range_index_mut_wrong(mut s: List[UInt8]):
    assume(len(s) == 5)
    var sub = s[1:3]
    sub[0] = 99
    prove(sub[0] == 5)  # FAILS


def range_index_mut_wrong_len(mut s: List[UInt8]):
    assume(len(s) == 5)
    var sub = s[1:3]
    prove(len(sub) == 3)  # FAILS: 1..3 has length 2, not 3
