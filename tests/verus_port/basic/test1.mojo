# verus-test: basic.rs::test1
# verus-expect: ok
def test1():
    prove(True)
    prove(not False)
    prove(True and True)
    prove(True or False)
    prove(True)
