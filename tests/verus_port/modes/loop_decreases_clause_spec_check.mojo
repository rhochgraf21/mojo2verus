# verus-test: modes.rs::loop_decreases_clause_spec_check
# verus-expect: reject
# `loop decreases foo() {}` -> `while True:` with `decreases(foo())`: an exec function in a spec position.
def foo() -> UInt64:
    return 0


def test():
    while True:
        decreases(foo())
