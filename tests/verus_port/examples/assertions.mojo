# verus-test: examples/assertions.rs
# verus-expect: fail
# expect-failures example (no FAILS markers): test, fails_expectations and fails_post fail.
def main():
    pass


def test(b: Bool):
    prove(b)


@requires(b)
def has_expectations(b: Bool):
    pass


def fails_expectations():
    has_expectations(False)


@ensures(False)
def fails_post():
    var x = 5
    var y = 7
