# verus-test: slices.rs::test_array_index
# verus-expect: fail 8
# `&[u8; 5]` is an `Array[UInt8, 5]` argument; `a[i]` is `a[i]`; `*a.index(i)` is `a.__getitem__(i)`;
# `&a[lo..hi]` is `a[lo:hi]` (a Span; Mojo aborts unless 0 <= lo <= hi <= len, like Rust);
# `a.index(lo..hi)` is the same `a[lo:hi]` (Mojo has no slice-object expression for the
# contiguous overload); `x@ == a@[lo..hi]` is `x == a[lo:hi]` (spec subrange).
def element(a: Array[UInt8, 5]):
    var x = a[2]
    prove(x == a[2])
    prove(x == a[3])  # FAILS


def element_bounds(a: Array[UInt8, 5]):
    var x = a[7]  # FAILS


def element_index(a: Array[UInt8, 5]):
    var x = a.__getitem__(2)
    prove(x == a[2])
    prove(x == a[3])  # FAILS


def element_index_bounds(a: Array[UInt8, 5]):
    var x = a.__getitem__(7)  # FAILS


def range(a: Array[UInt8, 5]):
    var x = a[1:3]
    prove(x == a[1:3])
    prove(x == a[2:4])  # FAILS


def range_bounds(a: Array[UInt8, 5]):
    var x = a[3:7]  # FAILS


def range_index(a: Array[UInt8, 5]):
    var x = a[1:3]
    prove(x == a[1:3])
    prove(x == a[2:4])  # FAILS


def range_index_bounds(a: Array[UInt8, 5]):
    var x = a[3:7]  # FAILS
