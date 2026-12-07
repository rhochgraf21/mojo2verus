# check-flags: --wrapping
# Float scalars through DType: `Scalar[DType.float64]`, `Scalar[.float32](...)`, `.cast[DType.float64]()` of an Int,
# and a function generic over its DType instantiated with a float. Floats are opaque to proofs (Phase C).
def scale[dtype: DType](x: Scalar[dtype], k: Scalar[dtype]) -> Scalar[dtype]:
    return x * k


def main():
    var a: Scalar[DType.float64] = 1.5
    var b = Scalar[.float32](2.0)
    var n = 3
    var c = n.cast[DType.float64]()
    print(a, b, c, scale[DType.float64](a, 2.0), scale(4, 5))
