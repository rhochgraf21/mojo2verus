# check-flags: --wrapping
# expect-unverified
# Thin function values: lambdas and functions stored, returned, reassigned, held in struct fields and Lists,
# and given as defaults. Each function type is an enum of the functions used as its values, called through a
# dispatcher. Also: comptime lambdas (module, struct and local), lambdas as struct parameters, immediate calls,
# `x.__iadd__(1)` on scalars, and `for ref` over an immutable List. Calls through function values are verified
# (`qa_fn_value_verified`); this program does not verify for other reasons (it indexes a variadic List of unknown
# length, and calls the default lambda parameter of a struct), so it is compared with Mojo only.


def make_adder() -> def(x: Int) thin -> Int:
    return lambda (x: Int) -> Int: x + 10


def with_default_arg(x: Int, cb: def(x: Int) thin -> Int = lambda (x: Int) -> Int: x + 1) -> Int:
    return cb(x)


def take_two(*fs: def(x: Int) thin -> Int) -> Int:
    return fs[0](1) + fs[1](1)


def double(x: Int) -> Int:
    return x * 2


struct Holder:
    var cb: def(x: Int) thin -> Int

    def __init__(out self):
        self.cb = lambda (x: Int) -> Int: x * 2


struct Scaled[f: def(x: Int) thin -> Int = lambda (x: Int) {} -> Int: x * 3]:
    var v: Int

    def __init__(out self, arg: Int):
        self.v = Self.f(arg)


comptime INC = lambda (x: Int) -> Int: x + 1
comptime ADD_LAM = lambda [N: Int](x: Int) {} -> Int: x + N


def total(args: List[Int]) -> Int:
    var t = 0
    for ref a in args:
        t += a
    return t


def main():
    print(make_adder()(5), with_default_arg(4), with_default_arg(4, lambda (x: Int) -> Int: x * 10))
    print(take_two(lambda (x: Int) -> Int: x + 1, double))
    var t: def(x: Int) thin -> Int = lambda (x: Int) -> Int: x + 1
    print(t(1))
    t = double
    print(t(21))
    var u = lambda (x: Int) -> Int: x + 100
    u = lambda (x: Int) -> Int: x + 1000
    print(u(1))
    var h = Holder()
    h.cb = lambda (x: Int) -> Int: x + 30
    print(h.cb(3), Scaled[lambda (x: Int) {} -> Int: x + 1](4).v, Scaled(4).v)
    comptime local_inc = lambda (x: Int) {} -> Int: x + 1
    comptime compose = lambda (x: Int) {} -> Int: local_inc(x) * 2
    print(INC(1), ADD_LAM[7](3), compose(4), (lambda (x: Int) {} -> Int: x * 2)(21))
    var n = 5
    var bump = lambda (mut x: Int) {}: x.__iadd__(3)
    bump(n)
    print(n, total([1, 2, 3]))
