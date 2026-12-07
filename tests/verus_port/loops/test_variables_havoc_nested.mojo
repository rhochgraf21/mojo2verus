# verus-test: loops.rs::test_variables_havoc_nested
# verus-expect: fail 1
@requires(a < 10)
def test(a: UInt64):
    var i = a
    while i < 20:
        decreases(20 - i)
        i = i + 1
        var j = a
        while j < 10:
            decreases(10 - j)
            j = j + 1
        prove(j == a)  # FAILS
