# verus-test: control_flow.rs::conditional_with_infinite_loop
# verus-expect: ok
# `let x = if b { 1 } else { loop { } };` -> statement form; `main(b)` renamed (Mojo's main takes no args).
@partial
def test(b: Bool):
    var x: Int
    if b:
        x = 1
    else:
        while True:
            pass
    prove(x == 1)
