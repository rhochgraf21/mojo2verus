# verus-test: user_defined_type_invariants.rs::mut_ref_nested_calls
# verus-expect: fail 1
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
# Partial port: test_nested_calls3 passes a block expression `{ assert(false); 0 }` as an argument (no
# Mojo counterpart); the remaining functions have 1 of the original 2 failures.
@wf(self.i <= self.j)
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


@ensures(i == x and result == y)
def set_to(mut i: UInt8, x: UInt8, y: UInt8) -> UInt8:
    i = x
    return y


def test_nested_calls():
    var x = X(5, 10)
    _ = set_to(x.j, set_to(x.i, 2, 3), 0)


def test_nested_calls2():
    var x = X(5, 10)
    _ = set_to(x.i, set_to(x.j, 3, 2), 0)  # FAILS
