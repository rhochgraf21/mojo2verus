# verus-test: user_defined_type_invariants.rs::test_mut_ref_nested_compound2
# verus-expect: fail 1
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
# `use_type_invariant(&*y)` / `(&y.x)` need no counterpart: @wf is assumed of every argument.
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


@wf(20 <= self.x.j and self.x.j < 30)
@fieldwise_init
struct Y(Copyable):
    var x: X


@requires(y.x.j < 100)
def test2_assign_op(mut y: Y):
    y.x.j += 2  # FAILS
