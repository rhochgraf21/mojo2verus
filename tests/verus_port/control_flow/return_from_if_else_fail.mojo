# verus-test: control_flow.rs::return_from_if_else_fail
# verus-expect: fail 2
# `let x = if b { 1 } else { return; };` -> statement form.
def test_return_from_else(b: Bool):
    var x: Int
    if b:
        x = 1
    else:
        return
    prove(b)
    prove(x == 1)
    prove(False)  # FAILS


def test_return_from_if(b: Bool):
    var x: Int
    if b:
        return
    else:
        x = 1
    prove(not b)
    prove(x == 1)
    prove(False)  # FAILS
