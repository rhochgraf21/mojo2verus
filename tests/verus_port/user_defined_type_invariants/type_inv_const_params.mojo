# verus-test: user_defined_type_invariants.rs::type_inv_const_params
# verus-expect: fail 2
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(self.i < N)  # the struct parameter `N` (`Self.N` is not accepted in @wf)
@fieldwise_init
struct S[N: UInt64](Copyable):
    var i: UInt64


def test_ctor_fail():
    var s = S[12](12)  # FAILS


def test_field_fail():
    var s = S[12](11)
    s.i = 13  # FAILS


def test_good():
    var s = S[12](11)
    s.i = 10


def test3[N: UInt64](s: S[N]):
    prove(s.i < N)


def test4(s: S[12]):
    prove(s.i < 12)
