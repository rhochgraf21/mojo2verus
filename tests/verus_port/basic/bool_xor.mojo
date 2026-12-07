# verus-test: basic.rs::bool_xor
# verus-expect: ok
def test1():
    prove((True ^ True) == False)
    prove((False ^ True) == True)
    prove((True ^ False) == True)
    prove((False ^ False) == False)
