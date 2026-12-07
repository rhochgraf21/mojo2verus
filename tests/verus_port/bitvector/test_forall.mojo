# verus-test: bitvector.rs::test_forall
# verus-expect: fail 1
# Binders of two different types are nested `forall`s.
@proof
def test():
    prove(forall(Int32, lambda x: forall(Int16, lambda y: implies(x == y, (x >> 2) == (y >> 2)))), by=bit_vector)
    prove(forall(Int32, lambda x: forall(Int16, lambda y: x >> 32 == y >> 16)), by=bit_vector)  # FAILS
