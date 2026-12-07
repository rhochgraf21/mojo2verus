# verus-test: default_trait.rs::test_default_option_u32_ok
# verus-expect: ok
# `Option<u32>::default()` -> `Optional[UInt32]()`; `== None` -> `is None`.
def test():
    var a = Optional[UInt32]()
    var b: Optional[UInt32] = Optional[UInt32]()
    var c = Optional[UInt32]()
    prove(a is None)
    prove(b is None)
    prove(c is None)
