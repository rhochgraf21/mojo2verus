from std.utils import Variant

comptime IB = Variant[Int, Bool]


@ensures(result == (v.isa[Int]() and v[Int] > 0))
def positive(v: IB) -> Bool:
    if v.isa[Int]():
        return v[Int] > 0
    return False


@requires(v.isa[Int]())
@ensures(result == v[Int] + 1)
@requires(v[Int] < 100)
def bump(v: IB) -> Int:
    return v[Int] + 1


@ensures(v.isa[Bool]())
@ensures(v[Bool] == flag)
def make_flag(mut v: IB, flag: Bool):
    v.set[Bool](flag)


def describe(v: IB) -> Int:
    if v.isa[Bool]():
        if v[Bool]:
            return 1
        return 0
    return 2


def main():
    var v: IB = 3
    print(positive(v), bump(v))
    var w = IB(False)
    print(v == w, describe(w), describe(v))
    make_flag(v, True)
    prove(v.isa[Bool]())
    print(v[Bool], describe(v))
    v = 7
    var old = v.replace[Bool, Int](False)
    prove(old == 7)
    print(old, v[Bool])
    var u = Variant[Int, Bool](True)
    print(u == v, u != v)
