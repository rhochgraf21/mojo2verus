# verus-test: match.rs::test4_fails3
# verus-expect: fail 1
def test():
    var x = (True, False)
    var y, z = x
    prove(y)
    y = False
    prove(not y)
    prove(z)  # FAILS
