# verus-test: loops.rs::recursive_call_in_loop_spec_fn_decrease
# verus-expect: ok
@spec
def f(x: UInt32) -> UInt32:
    return x


@decreases(f(x))
def test(x: UInt32):
    var y = x
    while x > 0 and y > 0:
        decreases(y)
        test(x - 1)
        y = y - 1
