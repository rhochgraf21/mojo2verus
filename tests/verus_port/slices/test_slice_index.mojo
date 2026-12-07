# verus-test: slices.rs::test_slice_index
# verus-expect: fail 8
# `&[u8]` is a `List[UInt8]` argument; `s[i]` is `s[i]`; `*s.index(i)` is `s.__getitem__(i)`;
# `&s[a..b]` is `s[a:b]` (a Span; Mojo aborts unless 0 <= a <= b <= len, like Rust); `s.index(a..b)`
# is the same `s[a:b]` (Mojo has no slice-object expression for the contiguous overload);
# `x@ == s@[a..b]` is `x == s[a:b]` (spec subrange).
def element(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[2]
    prove(x == s[2])
    prove(x == s[3])  # FAILS


def element_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[7]  # FAILS


def element_index(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s.__getitem__(2)
    prove(x == s[2])
    prove(x == s[3])  # FAILS


def element_index_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s.__getitem__(7)  # FAILS


def range(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[1:3]
    prove(x == s[1:3])
    prove(x == s[2:4])  # FAILS


def range_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[3:7]  # FAILS


def range_index(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[1:3]
    prove(x == s[1:3])
    prove(x == s[2:4])  # FAILS


def range_index_bounds(s: List[UInt8]):
    assume(len(s) == 5)
    var x = s[3:7]  # FAILS
