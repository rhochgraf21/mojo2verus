# verus-test: slices.rs::test_slice_index
# verus-expect: fail 8
# Span variant: `&[u8]` is a `Span[UInt8, _]` argument; `&s[a..b]` / `s.index(a..b)` is `s[a:b]` (a
# sub-Span; Mojo aborts unless 0 <= a <= b <= len, like Rust; inclusive ends are `b + 1`); `*s.index(i)` is
# `s.__getitem__(i)`; `x@ == s@[a..b]` is the spec subrange `x == s[a:b]`.
def element(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[2]
    prove(x == s[2])
    prove(x == s[3])  # FAILS


def element_bounds(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[7]  # FAILS


def element_index(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s.__getitem__(2)
    prove(x == s[2])
    prove(x == s[3])  # FAILS


def element_index_bounds(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s.__getitem__(7)  # FAILS


def range(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[1:3]
    prove(x == s[1:3])
    prove(x == s[2:4])  # FAILS


def range_bounds(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[3:7]  # FAILS


def range_index(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[1:3]
    prove(x == s[1:3])
    prove(x == s[2:4])  # FAILS


def range_index_bounds(s: Span[UInt8, _]):
    assume(len(s) == 5)
    var x = s[3:7]  # FAILS
