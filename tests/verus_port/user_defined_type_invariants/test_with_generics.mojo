# verus-test: user_defined_type_invariants.rs::test_with_generics
# verus-expect: fail 4
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(self.i == self.j)
@fieldwise_init
struct X[T: Copyable & Equatable & Deinitable](Copyable):
    var i: Self.T
    var j: Self.T


@fieldwise_init
struct Y[T: Copyable & Equatable & Deinitable](Copyable):
    var x: X[Self.T]


def test_ok():
    var x = X[UInt8](5, 5)


def test_fail():
    var x = X[UInt8](5, 7)  # FAILS


def test_ok2[T: Copyable & Equatable & Deinitable](a: T):
    var x = X[T](a.copy(), a.copy())


def test_fail2[T: Copyable & Equatable & Deinitable](a: T, b: T):
    var x = X[T](a.copy(), b.copy())  # FAILS


def test_fail3[T: Copyable & Equatable & Deinitable](mut a: X[T], b: T):
    a.i = b.copy()  # FAILS


def test_fail4[T: Copyable & Equatable & Deinitable](mut a: Y[T], b: T):
    a.x.i = b.copy()  # FAILS
