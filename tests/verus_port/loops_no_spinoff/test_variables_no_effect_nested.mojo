# verus-test: loops_no_spinoff.rs::test_variables_no_effect_nested
# verus-expect: ok
@partial
@requires(a < 10)
def test(a: UInt64):
    var i = a
    var k: UInt64 = 12
    while i < 20:
        var k = i
        i = i + 1
        while k < 20:
            k = k + 1
    k = k + 1
    prove(k == 13)
