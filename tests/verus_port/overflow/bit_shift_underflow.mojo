# verus-test: overflow.rs::bit_shift_underflow
# verus-expect: fail 1
# Verus reports this as a verification error ("possible bit shift underflow/overflow").
def test_underflow():
    var x: Int16 = 0
    var y: Int16 = -1

    var z = x << y  # FAILS
