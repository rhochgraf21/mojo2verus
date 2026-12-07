# verus-test: assert_by_compute.rs::float_cast_target_types_match
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `f as u8` -> `UInt8(f)`, `x as f32` -> `Float32(x)`.
@proof
def test(f: Float32, x: Int32):
    prove(Int32(UInt8(f)) == Int32(UInt8(f)), by=compute_only)
    prove(Int64(Float32(x)) == Int64(Float32(x)), by=compute_only)
