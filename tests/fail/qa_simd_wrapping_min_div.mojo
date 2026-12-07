# expect-error: precondition not satisfied
# Wrapping SIMD `//` must rule out `MIN // -1` lanes, as scalar wrapping division does.
@wrapping
def qdiv(a: SIMD[DType.int16, 4], b: SIMD[DType.int16, 4]) -> SIMD[DType.int16, 4]:
    return a // b


def main():
    print(qdiv(SIMD[DType.int16, 4](1, 2, 3, 4), SIMD[DType.int16, 4](1, 1, 1, 1)))
