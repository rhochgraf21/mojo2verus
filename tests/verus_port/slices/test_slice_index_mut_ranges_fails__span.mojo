# verus-test: slices.rs::test_slice_index_mut_ranges_fails
# verus-expect: fail 2
# Span variant: `&mut [u8]` is a `Span[mut=True, UInt8, _]` argument; `&mut s[a..b]` is `var sub = s[a:b]`
# (a mutable sub-Span aliasing `s`; inclusive ends are `b + 1`); `sub@` is `sub`; `old(s)@[a..b]` is `old(s)[a:b]`.
def range_index_mut_wrong(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[1:3]
    sub[0] = 99
    prove(sub[0] == 5)  # FAILS


def range_index_mut_wrong_len(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[1:3]
    prove(len(sub) == 3)  # FAILS: 1..3 has length 2, not 3
