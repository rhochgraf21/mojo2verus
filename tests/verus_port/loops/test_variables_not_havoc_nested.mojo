# verus-test: loops.rs::test_variables_not_havoc_nested
# verus-expect: ok
@requires(a < 10)
def test(a: UInt64):
    var i = a
    var j = a
    j = j + 2
    while i < 20:
        decreases(20 - i)
        i = i + 1
        var j = a
        while j < 20:
            decreases(20 - j)
            j = j + 1
    j = j + 2
    prove(j == a + 4)
