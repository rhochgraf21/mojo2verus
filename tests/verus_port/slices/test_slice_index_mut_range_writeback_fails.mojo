# verus-test: slices.rs::test_slice_index_mut_range_writeback_fails
# verus-expect: fail 1
# `&mut s[a..b]` is `var sub = s[a:b]` (a mutable Span aliasing `s`).
def range_writeback_wrong_value(mut s: List[UInt8]):
    assume(len(s) == 5)
    var sub = s[1:3]
    sub[0] = 99
    prove(s[1] == 5)  # FAILS
