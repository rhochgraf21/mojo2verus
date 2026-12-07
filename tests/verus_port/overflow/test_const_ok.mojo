# verus-test: overflow.rs::test_const_ok
# verus-expect: ok
comptime C: UInt8 = 254 + 1
