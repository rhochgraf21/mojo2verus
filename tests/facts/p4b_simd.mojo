from std.algorithm import vectorize

def main():
    var a = SIMD[DType.int32, 4](1, 2, 3, 4)
    var b = SIMD[DType.int32, 4](10)
    var c = a + b
    print(c, c[2], (a * b).reduce_add(), a.reduce_max(), a.reduce_min(), a.reduce_mul())
    var big = SIMD[DType.int8, 4](100, -100, 127, -128)
    print(big + big, big * SIMD[DType.int8, 4](2), -big)
    print(a // SIMD[DType.int32, 4](0, 2, 0, 3), a % SIMD[DType.int32, 4](2))
    print(a.eq(b), a.lt(SIMD[DType.int32, 4](3)), a == b, a != a)
    var m = a.lt(SIMD[DType.int32, 4](3))
    print(m.select(a, b), m.reduce_and(), m.reduce_or())
    c[0] = 99
    print(c, len(c))
    print(a.shift_left[1](), a.rotate_left[1](), a.reversed())
    print(Int32(5) == SIMD[DType.int32, 1](5))
    print(a << SIMD[DType.int32, 4](1), a >> SIMD[DType.int32, 4](1), a & SIMD[DType.int32, 4](1))
    var xs: List[Int] = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    def body[width: Int](i: Int) {mut xs}:
        print("call", width, i)
        for j in range(width):
            xs[i + j] = i * 10 + width
    vectorize[4](10, body)
    print(xs[0], xs[5], xs[9])
