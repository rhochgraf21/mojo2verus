# check-flags: --wrapping
# Transparent stdlib bodies: SIMD.clamp (a single-return body, verified) and math.gcd/lcm (loop bodies, run
# exactly through their translated stdlib source, opaque to proofs).
from std.math import gcd, lcm


def main():
    var x = SIMD[DType.int32, 4](1, 5, 9, -3)
    var lo = SIMD[DType.int32, 4](0, 0, 0, 0)
    var hi = SIMD[DType.int32, 4](4, 4, 4, 4)
    print(x.clamp(lo, hi))
    var a = Int32(7)
    print(a.clamp(Int32(0), Int32(5)))
    print(gcd(12, 18), gcd(0, 5), gcd(-4, 6), lcm(4, 6))
