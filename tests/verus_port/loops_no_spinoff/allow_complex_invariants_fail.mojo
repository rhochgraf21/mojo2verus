# verus-test: loops_no_spinoff.rs::allow_complex_invariants_fail
# verus-expect: fail 1
@partial
def test1():
    var i: UInt32 = 0
    while i < 100:
        invariant(i < 10)  # FAILS
        invariant(i <= 100)
        i = i + 1
