# Float SIMD vectors: exact IEEE lanes at run time, opaque to proofs. Reductions combine the upper half into the
# lower half until one lane is left, as Mojo does ([1e16, 1, -1e16, 1].reduce_add() is 2.0, not 1.0).


def main():
    var v = SIMD[DType.float32, 4](1.0, 2.0, 3.0, 4.0)
    print(v, v * 2.0, v + v, v - 1, v / 3.0)
    var w = SIMD[DType.float64, 4](1e16, 1.0, -1e16, 1.0)
    print(w.reduce_add(), w.reduce_max(), w.reduce_min(), w.reduce_mul())
    var u = SIMD[DType.float64, 8](1e16, 1.0, 1.0, 1.0, -1e16, 1.0, 1.0, 1.0)
    print(u.reduce_add())
    print(v[0], v.lt(SIMD[DType.float32, 4](2.0)), v == v, v.eq(v))
    var x = SIMD[DType.float64, 2](0.1, 0.2)
    print(x, x[0] + x[1], -x)
    var s = SIMD[DType.float32, 4](1)
    s[2] = 7.5
    print(s, Float64(v[1]))
    print(SIMD[DType.float64, 2](1.0 / 3.0, 2.5e-10), SIMD[DType.float32, 4]())
