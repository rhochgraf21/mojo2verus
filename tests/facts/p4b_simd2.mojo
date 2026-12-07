def main():
    var a = SIMD[DType.int32, 4](1, 2, 3, 4)
    print(a * 2, a + Int32(1))
    var m = SIMD[DType.bool, 4](True, False, True, True)
    print(m, m.reduce_and())
    var b = SIMD[DType.int, 2](5, -3)
    print(b, b.reduce_add())
    var c = SIMD[DType.uint8, 8](250)
    print(c + c, c.reduce_add())
    var s: Scalar[DType.int32] = 7
    var i: Int32 = s
    print(i, a.reduce_max())
