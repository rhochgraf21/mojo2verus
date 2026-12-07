# verus-test: arrays.rs::test_array_literals_lifetime
# verus-expect: reject
# Moving `b` twice is a Mojo compile error, as it is a Rust one.
def test2[T: Movable](var a: T, var b: T):
    var x: Array[T, 3] = [a^, b^, b^]
