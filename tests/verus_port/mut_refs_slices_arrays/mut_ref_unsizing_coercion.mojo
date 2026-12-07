# verus-test: mut_refs_slices_arrays.rs::mut_ref_unsizing_coercion
# verus-expect: fail 1
# `let a_ref: &mut [u64; 3] = &mut a; let a_ref2: &mut [u64] = a_ref;` (array reference coerced to a
# slice reference) is the mutable `Span(a)` over the array; `a_ref2[1] = 19` writes through to `a`.
# `a@ == seq![..]` is `a == [..]`.
def test():
    var a: Array[UInt64, 3] = [0, 1, 2]
    var a_ref2 = Span(a)

    a_ref2[1] = 19

    prove(a == [0, 19, 2])


def fails():
    var a: Array[UInt64, 3] = [0, 1, 2]
    var a_ref2 = Span(a)

    a_ref2[1] = 19

    prove(a == [0, 19, 2])
    prove(False)  # FAILS
