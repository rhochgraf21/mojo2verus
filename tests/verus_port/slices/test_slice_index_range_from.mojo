# verus-test: slices.rs::test_slice_index_range_from
# verus-expect: fail 2
# `&s[a..]` is `s[a:]` (a Span; aborts unless a <= len); `s@[a..b]` is `s[a:b]`.
def range_from(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[2:]
    prove(x == s[2:5])
    prove(x == s[1:5])  # FAILS


def range_from_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[7:]  # FAILS
