# verus-test: user_defined_type_invariants.rs::test_mut_ref_nested
# verus-expect: fail 3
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


def test(mut y: Y):
    y.x.i = 19  # FAILS (twice: X's and Y's invariants)


def test2(mut y: Y):
    y.x.j = 45  # FAILS


@requires(y.x.j == 26)
def test_ok(mut y: Y):
    y.x.i = 10
    y.x.j = 25
