# verus-test: user_defined_type_invariants.rs::array_of_structs
# verus-expect: fail 2
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
# `[A; 2]` is `Array[A, 2]`.
@wf(self.i <= self.j)
@fieldwise_init
struct A(Copyable):
    var i: UInt64
    var j: UInt64


@ensures(a == b)
def set_to(mut a: UInt64, b: UInt64):
    a = b


def test1():
    var x: Array[A, 2] = [A(0, 10), A(20, 30)]
    x[0].i = 1


def fails1():
    var x: Array[A, 2] = [A(0, 10), A(20, 30)]
    x[0].i = 15  # FAILS


def test2():
    var x: Array[A, 2] = [A(0, 10), A(20, 30)]
    set_to(x[0].i, 1)


def fails2():
    var x: Array[A, 2] = [A(0, 10), A(20, 30)]
    set_to(x[0].i, 15)  # FAILS
