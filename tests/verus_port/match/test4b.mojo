# verus-test: match.rs::test4b
# verus-expect: ok
def test():
    var x = (True, False)
    var y, z = x
    prove(y)
    y = False
    prove(not y)
    prove(not z)
