# verus-test: slices.rs::test_slice_index_range_full
# verus-expect: fail 1
# `&s[..]` is `s[:]`.
def range_full(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[:]
    prove(x == s)
    prove(len(x) == 4)  # FAILS
