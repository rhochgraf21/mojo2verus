# verus-test: bitvector.rs::test_issue415
# verus-expect: ok
# A `#[verifier(bit_vector)] proof fn` is a lemma whose body proves its ensures by(bit_vector) from its requires.
@proof
@requires(amt < 64)
@requires(val <= upper_bound)
@ensures((val >> amt) <= (upper_bound >> amt))
def lemma_shift_right_u64_upper_bound(val: UInt64, amt: UInt64, upper_bound: UInt64):
    prove((val >> amt) <= (upper_bound >> amt), by=bit_vector, requires=(amt < 64, val <= upper_bound))
