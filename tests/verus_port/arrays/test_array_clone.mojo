# verus-test: arrays.rs::test_array_clone
# verus-expect: ok
# `[0u8; 16]` is `Array[UInt8, 16](fill=0)`; `clone()` is `.copy()`.
def test():
    var a = Array[UInt8, 16](fill=0)
    var _b = a.copy()
