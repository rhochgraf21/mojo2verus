# verus-test: bitvector.rs::test_bool_variable_issue369
# verus-expect: ok
@proof
def test():
    var b = ghost(True)
    prove(implies(b, ((0 | UInt8(1)) == 1) == b), by=bit_vector)
