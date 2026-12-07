# verus-test: overflow.rs::test_const_fail
# verus-expect: fail 1
comptime C: UInt8 = 255 + 1  # FAILS
