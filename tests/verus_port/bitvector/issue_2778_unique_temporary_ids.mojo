# verus-test: bitvector.rs::issue_2778_unique_temporary_ids
# verus-expect: ok
# All divisors are positive, where Verus's Euclidean `/` `%` equal Mojo's floor `//` `%`.
@proof
def lemma_bv_crash(v: Int32):
    var lsb = ghost(Int32(1) if v % 2 == 1 else Int32(0))
    var v_shifted = ghost(Int32(v // 2))

    if v < 0:
        v_shifted = ghost(Int32(v + 1))
        v_shifted = ghost(Int32(-v_shifted))
        v_shifted = ghost(Int32(v_shifted // 2))
        v_shifted = ghost(Int32(v_shifted + 1))
        v_shifted = ghost(Int32(-v_shifted))

    prove(True, by=bit_vector, requires=(
        v_shifted == (v // 2 if v >= 0 else -((-v - 1) // 2) - 1),
        lsb == (Int32(1) if v % 2 == 1 else Int32(0)),
    ))
