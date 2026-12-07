# Literal forms from the manual's examples: nested t-strings, `FloatLiteral.infinity` / `negative_infinity` /
# `negative_zero` / `nan`, the std.math constants (exact FloatLiterals: `pi / 2.0` folds before rounding; a local
# `e` shadows the constant), `T.__init__(...)` as a constructor call.

from std.math import pi, e, tau


@fieldwise_init
struct P(Copyable, Writable):
    var x: Int


def main():
    var name = "world"
    print(String(t"Hello, {t"dear {name}"}!"))
    print(FloatLiteral.infinity, FloatLiteral.negative_infinity, FloatLiteral.negative_zero, FloatLiteral.nan)
    var half: Float64 = pi / 2.0
    print(pi, e, tau, half, pi * 3.0)
    try:
        raise Error("boom")
    except e:
        print(e)
    var q = P.__init__(4)
    print(q.x)
    var third = 7 / 2  # `/` on IntLiterals is a FloatLiteral
    print(third, 8 / 2, -7 / 2, (1 + 2) / 4 * 2, 7 // 2)
    var f32: Float32 = 1 / 3
    print(f32)
    var xs: List[Float64] = [-7.0, 7.0, 0.1, -0.0, 5.5]
    var ys: List[Float64] = [2.0, -2.0, 0.01, 3.0, 0.0]
    for x in xs:
        for y in ys:
            print(x // y)  # floor(x / y)
