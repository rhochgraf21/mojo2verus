# verus-test: control_flow.rs::conditional_with_infinite_while_loop
# verus-expect: ok
@partial
def foo(b: Bool):
    var x: Int
    if b:
        x = 1
    else:
        while True:
            pass
        x = 5
    prove(x == 1)
