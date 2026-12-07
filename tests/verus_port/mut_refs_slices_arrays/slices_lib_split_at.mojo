# verus-test: mut_refs_slices_arrays.rs::slices_lib_split_at
# verus-expect: fail 6
# Mojo's List/Span have no `split_at`: `let (a, b) = v.split_at(mid)` (and
# `v.as_mut_slice().split_at_mut(mid)`) is the pair of sub-Spans `var a = v[:mid]; var b = v[mid:]`
# (mutable views of `v` when `v` is mutable; Mojo allows both to be live and writes go through to `v`).
# `split_at(4)` on a 3-element list fails at `v[:4]` (Mojo aborts, Rust panics); `v[4:]` then follows
# from the assumed bound. `a@ == seq![..]` is `a == [..]`.
def test_split_at():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:2]
    var b = v[2:]
    prove(a == [1, 2])
    prove(b == [3])


def test_split_at_end():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:3]
    var b = v[3:]
    prove(a == [1, 2, 3])
    prove(len(b) == 0)


def test_split_at_out_of_bounds():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:4]  # FAILS
    var b = v[4:]


def test_split_at_mut():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:2]
    var b = v[2:]
    prove(a == [1, 2])
    prove(b == [3])
    a[1] = 20
    b[0] = 30
    prove(v == [1, 20, 30])


def test_split_at_mut_end():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:3]
    var b = v[3:]
    prove(a == [1, 2, 3])
    prove(len(b) == 0)
    a[1] = 20
    prove(v == [1, 20, 3])


def test_split_at_mut_out_of_bounds():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:4]  # FAILS
    var b = v[4:]


def fail_split_at():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:2]
    var b = v[2:]
    prove(a == [1, 2])
    prove(b == [3])
    prove(False)  # FAILS


def fail_split_at_end():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:3]
    var b = v[3:]
    prove(a == [1, 2, 3])
    prove(len(b) == 0)
    prove(False)  # FAILS


def fail_split_at_mut():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:2]
    var b = v[2:]
    prove(a == [1, 2])
    prove(b == [3])
    a[1] = 20
    b[0] = 30
    prove(v == [1, 20, 30])
    prove(False)  # FAILS


def fail_split_at_mut_end():
    var v: List[UInt64] = [1, 2, 3]
    var a = v[:3]
    var b = v[3:]
    prove(a == [1, 2, 3])
    prove(len(b) == 0)
    a[1] = 20
    prove(v == [1, 20, 3])
    prove(False)  # FAILS
