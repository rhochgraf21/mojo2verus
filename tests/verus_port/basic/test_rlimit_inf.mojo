# verus-test: basic.rs::test_rlimit_inf
# verus-expect: ok
@rlimit(infinity)
def test1():
    prove(True)
