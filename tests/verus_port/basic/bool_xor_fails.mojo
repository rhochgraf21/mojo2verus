# verus-test: basic.rs::bool_xor_fails
# verus-expect: fail 4
def test1():
    prove((True ^ True) == True)  # FAILS


def test2():
    prove((False ^ True) == False)  # FAILS


def test3():
    prove((True ^ False) == False)  # FAILS


def test4():
    prove((False ^ False) == True)  # FAILS
