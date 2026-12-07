# verus-test: basic.rs::test_rlimit_20
# verus-expect: ok
@rlimit(20)
def test1():
    prove(True)
    prove(not False)
    prove(True and True)
    prove(True or False)
    prove(True)
