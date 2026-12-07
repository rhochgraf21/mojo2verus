# verus-test: float.rs::cast_int_to_f16_unsupported
# verus-expect: reject
def test_i32_as_f16(n: Int32):
    var y: Float16 = Float16(n)
