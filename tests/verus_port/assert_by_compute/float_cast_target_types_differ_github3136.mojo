# verus-test: assert_by_compute.rs::float_cast_target_types_differ_github3136
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `f as u8` -> `UInt8(f)`, `as i32` -> `Int32(...)`.
@proof
def test(f: Float32):
    prove(Int32(UInt8(f)) == Int32(Int8(f)), by=compute_only)  # FAILS
