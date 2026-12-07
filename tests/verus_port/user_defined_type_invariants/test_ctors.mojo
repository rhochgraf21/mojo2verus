# verus-test: user_defined_type_invariants.rs::test_ctors
# verus-expect: fail 2
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
# Partial port: the tracked (proof-mode) constructions tr_test_exec1..3 have no Mojo counterpart (no
# tracked values); the exec half has 2 of the original 4 failures.
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


def test_exec1():
    var a = X(10, 100)


def test_exec2():
    var a = X(20, 100)  # FAILS


def test_exec3():
    var a = X(10, 100)
    var b = X(20, a.j)  # FAILS
