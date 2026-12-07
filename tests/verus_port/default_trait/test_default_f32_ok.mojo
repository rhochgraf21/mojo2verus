# verus-test: default_trait.rs::test_default_f32_ok
# verus-expect: ok
# `<T>::default()`, `let b: T = Default::default()` and UFCS `<T as Default>::default()` all become Mojo's
# default constructor `Float32()` (Mojo has a single spelling).
def test():
    var a = Float32()
    var b: Float32 = Float32()
    var c = Float32()
    prove(a == 0.0)
    prove(b == 0.0)
    prove(c == 0.0)
