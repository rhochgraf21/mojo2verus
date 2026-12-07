# verus-test: float.rs::f32_neg
# verus-expect: reject
# Partial port: the `&f32` negation (`-x2` with `x2 = &x`) has no Mojo counterpart (no references).
def test():
    var x: Float32 = 1.0
    var y = -x
