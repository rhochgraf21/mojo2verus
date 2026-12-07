comptime V4 = SIMD[DType.int32, 4]


@requires(forall(Int, lambda k: implies(0 <= k and k < 4, a[k] >= -1000 and a[k] <= 1000 and b[k] >= -1000 and b[k] <= 1000)))
@ensures(forall(Int, lambda k: implies(0 <= k and k < 4, result[k] == a[k] * 2 + b[k])))
def axpy(a: V4, b: V4) -> V4:
    return a * 2 + b


@requires(forall(Int, lambda k: implies(0 <= k and k < 4, v[k] >= 0 and v[k] <= 100)))
@ensures(result == v.reduce_add())
@ensures(result >= 0 and result <= 400)
def total(v: V4) -> Int32:
    return v.reduce_add()


@ensures(forall(Int, lambda k: implies(0 <= k and k < 4, result[k] >= a[k] and result[k] >= b[k])))
def vmax(a: V4, b: V4) -> V4:
    var m = a.gt(b)
    return m.select(a, b)


@wrapping
@ensures(forall(Int, lambda k: implies(0 <= k and k < 8, result[k] == UInt8(a[k] + a[k]))))
def double8(a: SIMD[DType.uint8, 8]) -> SIMD[DType.uint8, 8]:
    return a + a


def main():
    var a = V4(1, 2, 3, 4)
    var b = V4(10)
    var c = axpy(a, b)
    print(c, c[2], total(a), vmax(a, V4(3, 0, 5, 1)))
    prove(c[2] == 16)
    c[0] = 99
    print(c, len(c), a == b, a != b, a == V4(1, 2, 3, 4))
    var m = a.lt(V4(3))
    print(m, m.reduce_and(), m.reduce_or(), a.reduce_max(), a.reduce_min())
    print(a // V4(1, 2, 1, 3), a % V4(2), -a, a & V4(1), a << V4(1))
    print(double8(SIMD[DType.uint8, 8](200)))
