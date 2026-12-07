# verus-test: slices.rs::test_vec_index
# verus-expect: fail 8
# `&Vec<u8>` is a `List[UInt8]` argument; `v[i]` is `v[i]`; `*v.index(i)` is `v.__getitem__(i)`;
# `&v[lo..hi]` is `v[lo:hi]` (a Span; Mojo aborts unless 0 <= lo <= hi <= len, like Rust);
# `v.index(lo..hi)` is the same `v[lo:hi]` (Mojo has no slice-object expression for the
# contiguous overload); `x@ == v@[lo..hi]` is `x == v[lo:hi]` (spec subrange).
def element(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v[2]
    prove(x == v[2])
    prove(x == v[3])  # FAILS


def element_bounds(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v[7]  # FAILS


def element_index(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v.__getitem__(2)
    prove(x == v[2])
    prove(x == v[3])  # FAILS


def element_index_bounds(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v.__getitem__(7)  # FAILS


def range(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v[1:3]
    prove(x == v[1:3])
    prove(x == v[2:4])  # FAILS


def range_bounds(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v[3:7]  # FAILS


def range_index(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v[1:3]
    prove(x == v[1:3])
    prove(x == v[2:4])  # FAILS


def range_index_bounds(v: List[UInt8]):
    assume(len(v) == 5)
    var x = v[3:7]  # FAILS
