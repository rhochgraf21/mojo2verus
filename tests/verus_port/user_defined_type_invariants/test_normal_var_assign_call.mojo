# verus-test: user_defined_type_invariants.rs::test_normal_var_assign_call
# verus-expect: fail 4
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


@wf(20 <= self.x.j and self.x.j < 30)
@fieldwise_init
struct Y(Copyable):
    var x: X


@ensures(result == 10)
def get_i() -> UInt8:
    return 10


@ensures(result == 102)
def get_i_bad() -> UInt8:
    return 102


@ensures(result == 25)
def get_j() -> UInt8:
    return 25


@ensures(result == 102)
def get_j_bad() -> UInt8:
    return 102


def test1():
    var y = Y(X(12, 25))
    y.x.i = get_i()


def test1_bad():
    var y = Y(X(12, 25))
    y.x.i = get_i_bad()  # FAILS


def test2():
    var y = Y(X(12, 25))
    y.x.j = get_j()


def test2_bad():
    var y = Y(X(12, 25))
    y.x.j = get_j_bad()  # FAILS


def tup_test1():
    var y = (Y(X(12, 25)), 13)
    y[0].x.i = get_i()


def tup_test1_bad():
    var y = (Y(X(12, 25)), 13)
    y[0].x.i = get_i_bad()  # FAILS


def tup_test2():
    var y = (Y(X(12, 25)), 13)
    y[0].x.j = get_j()


def tup_test2_bad():
    var y = (Y(X(12, 25)), 13)
    y[0].x.j = get_j_bad()  # FAILS
