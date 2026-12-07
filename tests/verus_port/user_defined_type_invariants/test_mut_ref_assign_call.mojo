# verus-test: user_defined_type_invariants.rs::test_mut_ref_assign_call
# verus-expect: fail 2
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


@requires(20 <= y.x.j and y.x.j < 30 and 0 <= y.x.i and y.x.i < 15)
def test1(mut y: Y):
    y.x.i = get_i()


@requires(20 <= y.x.j and y.x.j < 30 and 0 <= y.x.i and y.x.i < 15)
def test1_bad(mut y: Y):
    y.x.i = get_i_bad()  # FAILS


@requires(20 <= y.x.j and y.x.j < 30 and 0 <= y.x.i and y.x.i < 15)
def test2(mut y: Y):
    y.x.j = get_j()


@requires(20 <= y.x.j and y.x.j < 30 and 0 <= y.x.i and y.x.i < 15)
def test2_bad(mut y: Y):
    y.x.j = get_j_bad()  # FAILS
