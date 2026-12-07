# verus-test: match.rs::test4_fails
# verus-expect: fail 1
def test():
    var y, z = (True, False)
    prove(not y)  # FAILS
    y = False
    prove(not y)
    prove(not z)
