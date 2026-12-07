# verus-test: basic.rs::test_exec_fun1
# verus-expect: ok
def f(x: UInt64) -> UInt64:
    return 5


def g(x: UInt64) -> UInt64:
    return f(x)
