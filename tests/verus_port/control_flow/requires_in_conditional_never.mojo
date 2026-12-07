# verus-test: control_flow.rs::requires_in_conditional_never
# verus-expect: fail 1
@requires(b)
def f(b: Bool) -> Bool:
    return True


def test() -> UInt64:
    if f(False):  # FAILS
        var a = 5
    else:
        return 9
    return 12
