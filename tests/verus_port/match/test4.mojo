# verus-test: match.rs::test4
# verus-expect: ok
def test():
    var y, z = (True, False)
    prove(y)
    y = False
    prove(not y)
    prove(not z)
