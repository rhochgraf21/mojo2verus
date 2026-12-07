# verus-test: loops_no_spinoff.rs::allow_complex_invariants_basic
# verus-expect: ok
# invariant_except_break / invariant -> invariant / invariant (no break in this loop).
@partial
def test1():
    var i: UInt32 = 0
    while i < 10:
        invariant(i <= 10)
        invariant(0 <= i and i <= 10)
        i = i + 1
    prove(i == 10)
