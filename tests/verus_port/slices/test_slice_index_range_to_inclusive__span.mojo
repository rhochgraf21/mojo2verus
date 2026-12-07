# verus-test: slices.rs::test_slice_index_range_to_inclusive
# verus-expect: fail 2
# Span variant: `&[u8]` is a `Span[UInt8, _]` argument; `&s[a..b]` / `s.index(a..b)` is `s[a:b]` (a
# sub-Span; Mojo aborts unless 0 <= a <= b <= len, like Rust; inclusive ends are `b + 1`); `*s.index(i)` is
# `s.__getitem__(i)`; `x@ == s@[a..b]` is the spec subrange `x == s[a:b]`.
def range_to_inclusive(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[: 3 + 1]
    prove(x == s[0:4])
    prove(x == s[0:3])  # FAILS


def range_to_inclusive_bounds(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[: 5 + 1]  # FAILS
