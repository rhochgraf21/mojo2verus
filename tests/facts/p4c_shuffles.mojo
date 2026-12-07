def main():
    var a = SIMD[DType.int32, 4](1, 2, 3, 4)
    print(a.shift_left[1](), a.shift_right[1](), a.rotate_left[1](), a.rotate_right[1](), a.reversed())
    print(a.shift_left[4](), a.rotate_left[3](), a.shift_right[3]())
    print(a.reduce_mul(), SIMD[DType.int8, 4](16, 16, 1, 3).reduce_mul(), SIMD[DType.int8, 4](100, 100, 0, 3).reduce_mul())
    var b = SIMD[DType.int128, 2](Int128.MAX, 1)
    print(b.reduce_add())
