# expect-error: postcondition not satisfied
@ensures(result[3] == a[3])
def dbl(a: SIMD[DType.int32, 4]) -> SIMD[DType.int32, 4]:
    return a.lt(SIMD[DType.int32, 4](0)).select(a, a + a)
