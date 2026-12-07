# verus-test: bitvector.rs::bitnot_signed_without_bit_vector
# verus-expect: ok
@proof
def in_a_local(x: Int8):
    var y = ghost(Int8(~x))
    prove(-128 <= y and y <= 127)
    prove(y == -x - 1)


def exec_i64(x: Int64):
    var y = ~x
    prove(y == -x - 1)
