# verus-test: user_defined_type_invariants.rs::test_with_generics_and_traits
# verus-expect: fail 4
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
trait Tr(Copyable, Deinitable):
    @spec
    def is_good(self) -> Bool:
        ...


@wf(self.i.is_good())
@fieldwise_init
struct X[T: Tr](Copyable):
    var i: Self.T
    var j: Self.T


@fieldwise_init
struct Y[T: Tr](Copyable):
    var x: X[Self.T]


# `impl Tr for u8`: Mojo cannot add a conformance to UInt8, so a wrapper struct U8 stands for u8.
@fieldwise_init
struct U8(Tr):
    var v: UInt8

    @spec
    def is_good(self) -> Bool:
        return 0 <= self.v and self.v < 15


def test_ok():
    var x = X[U8](U8(5), U8(7))


def test_fail():
    var x = X[U8](U8(20), U8(7))  # FAILS


@requires(a.is_good())
def test_ok2[T: Tr](a: T):
    var x = X[T](a.copy(), a.copy())


@requires(b.is_good())
def test_fail2[T: Tr](a: T, b: T):
    var x = X[T](a.copy(), b.copy())  # FAILS


def test_fail3[T: Tr](mut a: X[T], b: T):
    a.i = b.copy()  # FAILS


def test_fail4[T: Tr](mut a: Y[T], b: T):
    a.x.i = b.copy()  # FAILS
