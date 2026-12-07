# verus-test: consts.rs::test_generic_const_eval2
# verus-expect: ok
# `[u8; S]` -> `Array[UInt8, S]`.
comptime S: Int = 10


struct TestConst:
    var a: Array[UInt8, S]
