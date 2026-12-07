# verus-test: user_defined_type_invariants.rs::test_mut_ref_whole_ok
# verus-expect: ok
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


def test(mut x: X):
    x.i = 7


def test2():
    var x = X(10, 8)
    test(x)


def test3(mut x: X, x2: X):
    x = x2.copy()
