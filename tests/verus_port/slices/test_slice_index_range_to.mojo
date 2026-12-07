# verus-test: slices.rs::test_slice_index_range_to
# verus-expect: fail 4
# `&s[..b]` and `s.index(..b)` are `s[:b]` (a Span; aborts unless b <= len); `s@[a..b]` is `s[a:b]`.
def range_to(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[:3]
    prove(x == s[0:3])
    prove(x == s[0:4])  # FAILS


def range_to_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[:7]  # FAILS


def range_to_index(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[:3]
    prove(x == s[0:3])
    prove(x == s[0:4])  # FAILS


def range_to_index_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[:7]  # FAILS
