# verus-test: control_flow.rs::return_inside_while
# verus-expect: ok
def foo(b: Bool):
    var x = 5
    while b:
        invariant(x == 5)
        decreases(6 - x)
        x = 6
        return
