# check-flags: --wrapping
# Statement and expression forms: string and tuple expression statements, a lambda and a type as statements,
# `var x: NoneType = None`, `Tuple[...]( ...)`, `or_else` on Optional[String], comparisons of types, `self = Self(...)`
# in an initializer, `...` as a struct body, SIMD[dt, 1].MIN, an Int literal for a Float32, untyped comptime values
# larger than Int used at compile time, exact `/` in a `where` clause, a parametric comptime with `where`.
comptime big = 2 ** 200
comptime scaled = big // (2 ** 196)
comptime Mid[lo: Int, hi: Int]: Int where lo < hi = (lo + hi) // 2


struct Empty(ImplicitlyCopyable):
    ...


struct Retry:
    var attempts: Int
    var delay: Int

    def __init__(out self):
        self = Self(3)

    def __init__(out self, attempts: Int, delay: Int = 1000):
        self.attempts = attempts
        self.delay = delay


def even_only[size: Int]() -> Int where (size / 2) * 2 == size:
    return size


def main():
    "a string statement"
    (1, 2)
    ()
    lambda (x: Int) -> Int: x + 1
    SIMD[DType.int32, 4]
    var n: NoneType = None
    var t = Tuple[Int, String](1, "one")
    var x, y = t
    print(x, y)
    var g: Optional[String] = None
    print(g.or_else("default"))
    g = String("set")
    print(g.or_else("default"))
    print(Float32 == Scalar[DType.float32], Int8 == Int16, Float64 != SIMD[DType.float64, 1])
    var r = Retry()
    print(r.attempts, r.delay)
    print(SIMD[DType.int16, 1].MIN, SIMD[DType.uint8, 1].MAX)
    var c: Float32 = 42
    print(c)
    print(scaled, Mid[2, 10], even_only[4]())
