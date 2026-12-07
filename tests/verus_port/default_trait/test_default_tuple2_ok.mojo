# verus-test: default_trait.rs::test_default_tuple2_ok
# verus-expect: ok
# `(u32, bool)::default()` -> `Tuple[UInt32, Bool]()`; tuple equality written element-wise.
def test():
    var a = Tuple[UInt32, Bool]()
    var b: Tuple[UInt32, Bool] = Tuple[UInt32, Bool]()
    var c = Tuple[UInt32, Bool]()
    prove(a[0] == 0 and a[1] == False)
    prove(b[0] == 0 and b[1] == False)
    prove(c[0] == 0 and c[1] == False)
