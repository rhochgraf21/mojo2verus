# check-flags: --wrapping
# Reflected operators: an integer literal on the left of a SIMD vector or scalar (Mojo calls v.__radd__ etc.).
def main():
    var v = SIMD[DType.int32, 4](1, 2, 3, 4)
    print(2 + v, 2 * v, 10 - v, 100 // v, 7 % v, 1 << v, 255 & v, 1 | v, 3 ^ v)
    var a = Int32(3)
    print(2 + a, 10 - a, 7 // a)
