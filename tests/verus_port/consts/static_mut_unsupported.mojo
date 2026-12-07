# verus-test: consts.rs::static_mut_unsupported
# verus-expect: reject
# `static mut` -> module-level mutable `var`.
var x: UInt64 = 0
