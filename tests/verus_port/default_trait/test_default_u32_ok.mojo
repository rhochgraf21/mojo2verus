# verus-test: default_trait.rs::test_default_u32_ok
# verus-expect: ok
# `<T>::default()`, `let b: T = Default::default()` and UFCS `<T as Default>::default()` all become Mojo's
# default constructor `UInt32()` (Mojo has a single spelling).
def test():
    var a = UInt32()
    var b: UInt32 = UInt32()
    var c = UInt32()
    prove(a == 0)
    prove(b == 0)
    prove(c == 0)
