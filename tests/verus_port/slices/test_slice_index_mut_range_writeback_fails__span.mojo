# verus-test: slices.rs::test_slice_index_mut_range_writeback_fails
# verus-expect: fail 1
# Span variant: `&mut [u8]` is a `Span[mut=True, UInt8, _]` argument; `&mut s[a..b]` is `var sub = s[a:b]`
# (a mutable sub-Span aliasing `s`; inclusive ends are `b + 1`); `sub@` is `sub`; `old(s)@[a..b]` is `old(s)[a:b]`.
def range_writeback_wrong_value(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[1:3]
    sub[0] = 99
    prove(s[1] == 5)  # FAILS
