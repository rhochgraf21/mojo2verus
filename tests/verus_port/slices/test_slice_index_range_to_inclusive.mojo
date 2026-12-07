# verus-test: slices.rs::test_slice_index_range_to_inclusive
# verus-expect: fail 2
# Mojo has no inclusive slices: `&s[..=b]` is `s[:b + 1]`; `s@[a..b]` is `s[a:b]`.
def range_to_inclusive(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[: 3 + 1]
    prove(x == s[0:4])
    prove(x == s[0:3])  # FAILS


def range_to_inclusive_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[: 5 + 1]  # FAILS
