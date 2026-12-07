# The implicit member reference `.int32` (a DType) and `x.cast[dt]()`, which equals the conversion `Scalar[dt](x)`
# (truncating; to bool: non-zero), lane by lane for SIMD vectors.
@ensures(result == Int8(x))
def narrow(x: Int64) -> Int8:
    return x.cast[.int8]()


def main():
    var v = SIMD[.int32, 4](70000, -1, 5, 128)
    print(v * 2)
    var x = Scalar[.uint8](250)
    print(x + 5)
    var a = Int64(300)
    print(a.cast[DType.int8](), narrow(a), Int64(-1).cast[DType.uint16](), UInt8(200).cast[.int8]())
    print(v.cast[DType.int8](), v.cast[DType.bool](), v.cast[.uint16]())
    print(Int64(5).cast[DType.bool](), Int64(0).cast[DType.bool]())
