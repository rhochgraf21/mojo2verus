# verus-test: overflow.rs::underflow
# verus-expect: fail 1
def underflow():
    var a: UInt64 = 0
    a = a - 1  # FAILS
