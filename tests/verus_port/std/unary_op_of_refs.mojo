# verus-test: std.rs::unary_op_of_refs
# verus-expect: ok
# Mojo has no references to scalars; `x_ref` is the same value. `by(compute_only)` on a bitwise
# fact is `by=bit_vector`.
def test_not():
    var x = False
    var x_ref = x
    var y1 = not x
    var y2 = not x_ref
    prove(y1 == True)
    prove(y2 == True)


def test_bitnot():
    var x: UInt8 = 0
    var x_ref = x
    prove(~UInt8(0) == 255, by=bit_vector)
    var y1 = ~x
    var y2 = ~x_ref
    prove(y1 == 255)
    prove(y2 == 255)


def test_neg():
    var x: Int8 = 10
    var x_ref = x
    var y1 = -x
    var y2 = -x_ref
    prove(y1 == -10)
    prove(y2 == -10)
