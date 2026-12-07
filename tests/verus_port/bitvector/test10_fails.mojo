# verus-test: bitvector.rs::test10_fails
# verus-expect: fail 1
# A `#[verifier(bit_vector)] proof fn` is a lemma whose body proves its ensures by(bit_vector).
@proof
@ensures(forall(UInt64, lambda i: (UInt64(1) << i) > 0))
def f2():  # FAILS
    prove(forall(UInt64, lambda i: (UInt64(1) << i) > 0), by=bit_vector)
