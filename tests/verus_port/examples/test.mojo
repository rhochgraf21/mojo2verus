# verus-test: examples/test.rs
# verus-expect: ok
@requires(a < 100)
def foo(a: UInt64) -> UInt64:
    return a + 1


def main():
    var c: UInt64 = 1
    var b: UInt64 = 3
    b = 4
    b = foo(c)
