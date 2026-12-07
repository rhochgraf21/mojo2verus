# verus-test: exec_closures.rs::name_collisions
# verus-expect: fail 7
# test8/test9: the requires `x == 5 && { let x = y; x != 5 }` is `x == 5 and y != 5` (no spec let-blocks).
def test1(b: Bool):
    var x: UInt64 = 5

    @requires(x == 6)
    def f(x: UInt64):
        pass

    f(6)


def test2(b: Bool):
    var x: UInt64 = 5

    @requires(x == 6)
    def f(x: UInt64):
        prove(False)  # FAILS

    f(6)


def test3(b: Bool):
    var x: UInt64 = 5

    @requires(x == 6)
    @ensures(result == 7)
    def f(x: UInt64) -> UInt64:
        return UInt64(7)

    var t = f(6)
    prove(t == 7)


def test4(b: Bool):
    var x: UInt64 = 7

    @requires(x == 6)
    @ensures(result == 7)  # FAILS
    def f(x: UInt64) -> UInt64:
        return UInt64(8)

    var t = f(6)
    prove(t == 7)


def test5(b: Bool):
    var x: UInt64 = 7

    @requires(x == 6)
    def f(x: UInt64):
        @requires(x == 19)
        def g(x: UInt64):
            prove(False)  # FAILS


def test6(b: Bool):
    var x: UInt64 = 7

    @requires(x == 6)
    def f(x: UInt64):
        @requires(x == 19)
        def g(x: UInt64):
            pass

        prove(g.requires(19))
        prove(g.requires(6))  # FAILS


def test7(b: Bool):
    var x: UInt64 = 7

    @requires(x == 6)
    def f(x: UInt64):
        prove(x == 6)
        var x2 = 19
        prove(x2 == 19)
        prove(False)  # FAILS


def test8(b: Bool):
    var x: UInt64 = 7

    @requires(x == 5 and y != 5)
    def f(x: UInt64, y: UInt64):
        prove(x == 5)
        prove(y != 5)
        prove(False)  # FAILS


def test9(b: Bool):
    var x: UInt64 = 7

    @requires(x == 5 and y != 5)
    def f(x: UInt64, y: UInt64):
        pass

    prove(f.requires(5, 7))
    prove(f.requires(5, 5))  # FAILS
