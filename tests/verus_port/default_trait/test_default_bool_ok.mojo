# verus-test: default_trait.rs::test_default_bool_ok
# verus-expect: ok
# `<T>::default()`, `let b: T = Default::default()` and UFCS `<T as Default>::default()` all become Mojo's
# default constructor `Bool()` (Mojo has a single spelling).
def test():
    var a = Bool()
    var b: Bool = Bool()
    var c = Bool()
    prove(a == False)
    prove(b == False)
    prove(c == False)
