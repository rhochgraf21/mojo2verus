# Wrapping SIMD `//` and `%`: zero divisors give 0; `MIN // -1` is ruled out by a precondition (Mojo's result
# there is unreliable, tests/facts/qa_min_div.mojo).
@wrapping
@requires(forall(Int, lambda k: implies(0 <= k and k < 4, not (a[k] == Int16.MIN and b[k] == -1))))
@ensures(forall(Int, lambda k: implies(0 <= k and k < 4 and b[k] == 0, result[k] == 0)))
def qdiv(a: SIMD[DType.int16, 4], b: SIMD[DType.int16, 4]) -> SIMD[DType.int16, 4]:
    return a // b


@wrapping
@requires(forall(Int, lambda k: implies(0 <= k and k < 4, not (a[k] == Int16.MIN and b[k] == -1))))
def qmod(a: SIMD[DType.int16, 4], b: SIMD[DType.int16, 4]) -> SIMD[DType.int16, 4]:
    return a % b


def main():
    var a = SIMD[DType.int16, 4](-32768, 7, -7, 100)
    var b = SIMD[DType.int16, 4](2, 0, 2, -3)
    print(qdiv(a, b), qmod(a, b))
