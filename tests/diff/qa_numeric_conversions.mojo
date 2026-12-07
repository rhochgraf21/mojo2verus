# check-flags: --wrapping
# SIMD lane conversions (.cast[dt]() and SIMD[dt, w](v)), float-to-integer truncation toward zero, and rebind to
# the value's own type. A NaN or out-of-range float-to-integer conversion is undefined in Mojo: the translation
# stops "not comparable" there (not exercised here).


def take8(x: SIMD[DType.float32, 8]) -> Float32:
    return x.reduce_add()


def generic[n: SIMDLength](x: SIMD[DType.float32, n]):
    comptime if n == 8:
        print(take8(rebind[SIMD[DType.float32, 8]](x)))


def main():
    var simd1 = SIMD[DType.float32, 4](2.2, 3.3, 4.4, 5.5)
    var simd2 = SIMD[DType.int16, 4](-1, 2, -3, 4)
    print(simd1 * simd2.cast[DType.float32](), simd2 + SIMD[DType.int16, 4](simd1))
    print(SIMD[DType.float32, 4](-2.7, 2.7, -0.5, 1e9).cast[DType.int32](), simd2.cast[DType.uint8]())
    var f: Float64 = -3.99
    print(Int(f), Int8(Float32(100.9)), UInt16(Float64(65535.5)), Float32(Int16(12)) * 0.75)
    generic(SIMD[DType.float32, 8](1.5))
