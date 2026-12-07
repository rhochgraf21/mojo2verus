# expect-error: index in bounds
# Mojo does not check SIMD lane indices (an out-of-range read is garbage).
def lane(a: SIMD[DType.int32, 4], k: Int) -> Int32:
    return a[k]
