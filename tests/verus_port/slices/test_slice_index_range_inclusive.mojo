# verus-test: slices.rs::test_slice_index_range_inclusive
# verus-expect: fail 2
# Mojo has no inclusive slices: `&s[a..=b]` is `s[a:b + 1]`; `s@[a..b]` is `s[a:b]`.
def range_inclusive(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[1 : 3 + 1]
    prove(x == s[1:4])
    prove(x == s[1:3])  # FAILS


def range_inclusive_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[1 : 5 + 1]  # FAILS
