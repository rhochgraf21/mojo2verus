# verus-test: loops.rs::test_variables_havoc_basic
# verus-expect: fail 1
@requires(a < 10)
def test(a: UInt64):
    var i = a
    while i < 20:
        decreases(20 - i)
        i = i + 1
    prove(i == a)  # FAILS
