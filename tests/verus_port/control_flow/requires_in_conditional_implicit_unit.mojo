# verus-test: control_flow.rs::requires_in_conditional_implicit_unit
# verus-expect: fail 1
@requires(b)
def f(b: Bool) -> Bool:
    return True


def test() -> UInt64:
    var a: UInt64 = 5
    if f(False):  # FAILS
        a = 7
    else:
        a = 9
    return a
