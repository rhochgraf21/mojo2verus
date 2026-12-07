# verus-test: loops_no_spinoff.rs::test_variables_havoc_nested
# verus-expect: fail 1
@partial
@requires(a < 10)
def test(a: UInt64):
    var i = a
    while i < 20:
        i = i + 1
        var j = a
        while j < 10:
            j = j + 1
        prove(j == a)  # FAILS
