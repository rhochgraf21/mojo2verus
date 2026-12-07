# verus-test: basic.rs::test_mut_param
# verus-expect: fail 1
# Rust by-value `mut x` parameter -> Mojo owned `var x` argument.
@requires(x < 10)
@ensures(x < 10)  # mut params are always evaluated to their original value in postconditions
def test1(var x: UInt32):
    prove(x < 20)
    x = 100
    prove(x == 100)


@requires(x < 10)
@ensures(x == 100)  # FAILS
def test2(var x: UInt32):
    prove(x < 20)
    x = 100
    prove(x == 100)


@proof
def test3(var x: int):
    x += 1


@fieldwise_init
struct T(Copyable, Movable):
    var x: Int32
    var y: UInt64


def test4(var t: T):
    var y = t.y
    t.x = 100
    prove(t.x == 100)
    prove(t.y == y)
