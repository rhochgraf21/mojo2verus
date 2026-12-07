# verus-test: option.rs::test_unwrap_or_default
# verus-expect: ok
# `unwrap_or_default()` -> `or_else(UInt32())` (`UInt32()` is the default value, 0).
def test_unwrap_or_default_some():
    var opt: Optional[UInt32] = UInt32(42)
    var val: UInt32 = opt.or_else(UInt32())
    prove(val == 42)


def test_unwrap_or_default_none():
    var opt: Optional[UInt32] = None
    var val: UInt32 = opt.or_else(UInt32())
    prove(val == 0)
