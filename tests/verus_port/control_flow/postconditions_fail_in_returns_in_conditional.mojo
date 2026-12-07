# verus-test: control_flow.rs::postconditions_fail_in_returns_in_conditional
# verus-expect: fail 4
# `let x = if b { 5 } else { return; };` -> Mojo has no block expressions: the statement form
# (declare x, assign or return in each branch).
@ensures(False)
def postcondition_fail_if(b: Bool):
    var x: Int
    if b:
        x = 5
    else:
        return  # FAILS
    assume(False)


@ensures(False)
def postcondition_fail_else(b: Bool):
    var x: Int
    if b:
        return  # FAILS
    else:
        x = 5
    assume(False)


@ensures(result == 4)
def postcondition_fail_if_value(b: Bool) -> UInt8:
    var x: Int
    if b:
        return 7  # FAILS
    else:
        x = 5
    return 4


@ensures(result == 4)
def postcondition_fail_else_value(b: Bool) -> UInt8:
    var x: Int
    if b:
        x = 5
    else:
        return 7  # FAILS
    return 4
