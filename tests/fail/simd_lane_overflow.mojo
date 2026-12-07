# expect-error: precondition not satisfied
# One lane can overflow (Mojo would wrap it silently).
def add(a: SIMD[DType.int8, 4]) -> SIMD[DType.int8, 4]:
    return a + SIMD[DType.int8, 4](100)
