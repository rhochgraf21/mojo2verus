# verus-test: control_flow.rs::requires_in_conditional_pure
# verus-expect: fail 1
@requires(b)
def f(b: Bool) -> Bool:
    return True


def test() -> UInt64:
    if f(False):  # FAILS
        return 20
    else:
        return 30
