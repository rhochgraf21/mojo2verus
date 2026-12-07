# verus-test: examples/assorted_demo.rs
# verus-expect: ok
# `verus_builtin::mul(a, b)` on u64 is the truncated product: `UInt64(a * b)` in specs.
# gcd_external (#[verifier::external]) is inlined as the body of the trusted gcd.
def main():
    var x = 3
    var y = 4
    prove(x != y)


@fieldwise_init
struct Train(Copyable):
    var cars: UInt64


def main2():
    var t = Train(10)
    var q = Train(10)
    prove(t == q)


@spec
def mul(a: UInt64, b: UInt64) -> UInt64:
    return UInt64(a * b)


@spec
def divides(v: UInt64, d: UInt64) -> Bool:
    return exists(UInt64, lambda k: mul(d, k) == v)


@trusted
@requires(a >= 0 and b >= 0)
@ensures(divides(a, result) and divides(b, result))
def gcd(a: UInt64, b: UInt64) -> UInt64:
    var i = a
    while i >= 1:
        if a % i == 0 and b % i == 0:
            break
        i -= 1
    return i


def main3():
    var x: UInt64 = 42
    var y: UInt64 = 182
    var z = gcd(x, y)
    prove(divides(x, z))
    prove(divides(y, z))
