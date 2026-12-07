# verus-test: std.rs::unsigned_wrapping_mul
# verus-expect: ok
# `wrapping_mul` is Mojo's (wrapping) `*` in a @wrapping function.
@wrapping
def test():
    var i = UInt16(255) * 253
    prove(i == 64515)
    i = UInt16(256) * 256
    prove(i == 0)
    i = UInt16(257) * 259
    prove(i == 1027)
