# verus-test: default_trait.rs::test_default_f64_ok
# verus-expect: ok
# `<T>::default()`, `let b: T = Default::default()` and UFCS `<T as Default>::default()` all become Mojo's
# default constructor `Float64()` (Mojo has a single spelling).
def test():
    var a = Float64()
    var b: Float64 = Float64()
    var c = Float64()
    prove(a == 0.0)
    prove(b == 0.0)
    prove(c == 0.0)
