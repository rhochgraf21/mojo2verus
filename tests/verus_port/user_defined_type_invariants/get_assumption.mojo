# verus-test: user_defined_type_invariants.rs::get_assumption
# verus-expect: fail 2
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
# `use_type_invariant(&x)` needs no counterpart (@wf is assumed of arguments). Partial port: the
# tracked/proof-mode variants test_proof_mode and test_tracked_type (both verify) are omitted.
@wf(0 <= self.i and self.i < 15)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


def test(x: X):
    prove(0 <= x.i and x.i < 15)


def test_fail():
    var x = X(20, 20)  # FAILS


def test_fail2():
    var x = X(2, 20)
    x.i = 20  # FAILS
