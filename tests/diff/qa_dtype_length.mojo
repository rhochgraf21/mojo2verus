# `v.dtype` / `v.length` of SIMD and scalar values and types are compile-time values; a DType prints its name;
# DType equality is a compile-time Bool.

def show[t: DType, s: SIMDLength, //](v: SIMD[t, s]):
    print(t, Int(s), v.dtype, Int(v.length))

def main():
    var x = SIMD[DType.int32, 2](4, 8)
    print(x.dtype, Int(x.length), Int(SIMD[DType.float32, 2].length))
    show(x)
    show(SIMD[DType.float64, 4](1))
    var b: UInt8 = 3
    b += 1
    print(b.dtype, DType.bool, Int(Int64(5).dtype == DType.int64))
