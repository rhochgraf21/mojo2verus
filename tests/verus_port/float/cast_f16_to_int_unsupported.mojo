# verus-test: float.rs::cast_f16_to_int_unsupported
# verus-expect: reject
def test_f16_as_i32(f: Float16):
    var n: Int32 = Int32(f)
