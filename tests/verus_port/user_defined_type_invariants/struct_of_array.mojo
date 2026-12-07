# verus-test: user_defined_type_invariants.rs::struct_of_array
# verus-expect: fail 2
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
@wf(self.array[0] <= self.array[1])
@fieldwise_init
struct A(Copyable):
    var array: Array[UInt64, 2]


@ensures(a == b)
def set_to(mut a: UInt64, b: UInt64):
    a = b


def test1():
    var x = A([UInt64(0), UInt64(10)])
    x.array[0] = 1


def fails1():
    var x = A([UInt64(0), UInt64(10)])
    x.array[0] = 15  # FAILS


def test2():
    var x = A([UInt64(0), UInt64(10)])
    set_to(x.array[0], 1)


def fails2():
    var x = A([UInt64(0), UInt64(10)])
    set_to(x.array[0], 15)  # FAILS
