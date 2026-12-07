# verus-test: float.rs::cast_f16_to_f64_unsupported
# verus-expect: reject
def test_f16_as_f64(f: Float16):
    var d: Float64 = Float64(f)
