# check-flags: --wrapping
# `a ** e` on run-time integers is Mojo's `_powi`: exact when the power fits (strict mode requires it), 1 / +-1 / 0
# for negative exponents, wrapping otherwise (here, --wrapping); float powers with integral exponents are
# square-and-multiply.


def power(a: Int, b: Int) -> Int:
    return a ** b


def main():
    var a = 3
    var b = 4
    var c = -2
    var z = 0
    print(a ** b, c ** 3, a ** z, z ** z, power(-3, 5))
    var m = -1
    print(a ** m, m ** m, (-m) ** m, Int(-1) ** Int(-4))
    var f = 2.0
    var three = 3.0
    print(f ** 3, f ** three, f ** -2.0)
    var u: UInt8 = 3
    print(u ** UInt8(5), power(3, 41), power(2, 64))
