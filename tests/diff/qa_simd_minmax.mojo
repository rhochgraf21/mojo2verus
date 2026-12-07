# check-flags: --wrapping
# Found by the stdlib-tests corpus (math/test_max.mojo) once std.testing assertions ran: min/max of SIMD vectors
# were translated as one Rust comparison of whole arrays (lexicographic), not lane by lane as in Mojo. Bool
# min/max are `and`/`or` (Verus has no ordering on Bool).
def main():
    var a = SIMD[DType.int32, 4](1, 9, 3, 7)
    var b = SIMD[DType.int32, 4](5, 2, 3, 8)
    var hi = max(a, b)
    var lo = min(a, b)
    print(hi[0], hi[1], hi[2], hi[3], lo[0], lo[1], lo[2], lo[3])
    var p = SIMD[DType.bool, 4](True, True, False, False)
    var q = SIMD[DType.bool, 4](False, True, False, True)
    var m = max(p, q)
    print(m[0], m[1], m[2], m[3], max(True, False), min(True, False))
