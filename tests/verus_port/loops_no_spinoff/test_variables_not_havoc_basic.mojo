# verus-test: loops_no_spinoff.rs::test_variables_not_havoc_basic
# verus-expect: ok
@partial
@requires(a < 10)
def test(a: UInt64):
    var i = a
    var j = a
    j = j + 2
    while i < 20:
        prove(a < 10)
        i = i + 1
    j = j + 2
    prove(j == a + 4)
