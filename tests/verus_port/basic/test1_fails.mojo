# verus-test: basic.rs::test1_fails
# verus-expect: fail 1
def test1():
    prove(True)
    prove(True and False)  # FAILS
    prove(False)
    prove(False)
