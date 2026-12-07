# verus-test: consts.rs::test1_fails2
# verus-expect: reject
comptime C: UInt64 = S
comptime S: UInt64 = C
