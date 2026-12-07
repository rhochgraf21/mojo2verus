# verus-test: match.rs::test4_fails2
# verus-expect: fail 1
def test():
    var y, z = (True, False)
    prove(y)
    y = False
    prove(y)  # FAILS
    prove(not z)
