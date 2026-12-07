# verus-test: user_defined_type_invariants.rs::test_mut_ref_whole_fail
# verus-expect: fail 1
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


def test(mut x: X):
    x.i = 100  # FAILS


def test2():
    var x = X(10, 8)
    test(x)
