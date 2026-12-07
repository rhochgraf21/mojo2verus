# verus-test: user_defined_type_invariants.rs::mut_ref_tests
# verus-expect: fail 5
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


@wf(self.i == self.j)
@fieldwise_init
struct Y(Copyable):
    var i: UInt8
    var j: UInt8


def mutate_int(mut i: UInt8):
    pass


def test1():
    var x = X(10, 8)
    mutate_int(x.j)


def test2():
    var x = X(10, 8)
    mutate_int(x.i)  # FAILS


@ensures(i == j)
def mutate_int2(mut i: UInt8, mut j: UInt8):
    i = 100
    j = 100


def test4():
    var x = X(10, 8)
    mutate_int2(x.i, x.j)  # FAILS


def test5():
    var y = Y(8, 8)
    mutate_int2(y.i, y.j)


@wf(self.x.i == self.y.i)
@fieldwise_init
struct Z(Copyable):
    var x: X
    var y: Y


@ensures(a == 10 and b == 30 and c == 10 and d == 10)
def mutate_int4_meet_all(mut a: UInt8, mut b: UInt8, mut c: UInt8, mut d: UInt8):
    assume(False)


@ensures(a == 20 and b == 30 and c == 20 and d == 20)
def mutate_int4_fail_x(mut a: UInt8, mut b: UInt8, mut c: UInt8, mut d: UInt8):
    assume(False)


@ensures(a == 10 and b == 30 and c == 10 and d == 11)
def mutate_int4_fail_y(mut a: UInt8, mut b: UInt8, mut c: UInt8, mut d: UInt8):
    assume(False)


@ensures(a == 10 and b == 30 and c == 11 and d == 11)
def mutate_int4_fail_z(mut a: UInt8, mut b: UInt8, mut c: UInt8, mut d: UInt8):
    assume(False)


def test8():
    var x = X(8, 8)
    var y = Y(8, 8)
    var z = Z(x^, y^)
    mutate_int4_meet_all(z.x.i, z.x.j, z.y.i, z.y.j)


def test9():
    var x = X(8, 8)
    var y = Y(8, 8)
    var z = Z(x^, y^)
    mutate_int4_fail_x(z.x.i, z.x.j, z.y.i, z.y.j)  # FAILS


def test10():
    var x = X(8, 8)
    var y = Y(8, 8)
    var z = Z(x^, y^)
    mutate_int4_fail_y(z.x.i, z.x.j, z.y.i, z.y.j)  # FAILS


def test11():
    var x = X(8, 8)
    var y = Y(8, 8)
    var z = Z(x^, y^)
    mutate_int4_fail_z(z.x.i, z.x.j, z.y.i, z.y.j)  # FAILS
