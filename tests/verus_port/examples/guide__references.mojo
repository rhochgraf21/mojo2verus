# verus-test: examples/guide/references.rs
# verus-expect: ok
# Mojo has no references to scalars; `&x` reads are the values themselves. `&mut` arguments are
# `mut` arguments; `*old(a)` in a body is `old(a)`.
def immutable_references_example():
    var x: UInt32 = 0
    var y: UInt32 = 0
    var immut_ref_x = x
    var immut_ref_y = y
    prove(x == 0)
    prove(immut_ref_x == 0)
    prove(immut_ref_x == immut_ref_y)


@ensures(a == 2)
def modify_y(mut a: UInt32):
    a = 2


def mutable_example():
    var y: UInt32 = 1
    prove(y == 1)
    modify_y(y)
    prove(y == 2)


@requires(a < 0xFFFFFFFF)
@ensures(a == old(a) + 1)
def increment(mut a: UInt32):
    a = a + 1


def caller():
    var z: UInt32 = 0
    increment(z)
    prove(z == 1)


@requires(a == 0)
def check_and_assert(mut a: UInt32):
    prove(old(a) == 0)
    a = a + 1
    prove(a == 1)
    a = a + 1
    prove(a == 2)
    prove(old(a) == 0)


def asserts():
    var x: UInt32 = 0
    check_and_assert(x)


@requires(b == 10)
@ensures(b == 0)
def decrease(mut b: UInt32):
    var i: UInt32 = 0
    while b > 0:
        invariant(b == 10 - i)
        decreases(b)
        b = b - 1
        i = i + 1
        prove(b == 10 - i)
    prove(b == 0)
    prove(old(b) == 10)


def complex_example():
    var d: UInt32 = 10
    decrease(d)
    prove(d == 0)


def main():
    pass
