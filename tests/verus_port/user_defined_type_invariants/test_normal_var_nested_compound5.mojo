# verus-test: user_defined_type_invariants.rs::test_normal_var_nested_compound5
# verus-expect: fail 1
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


def tup_test2_assign_op():
    var y = (Y(X(12, 25)), 19)
    y[0].x.j += 7  # FAILS
