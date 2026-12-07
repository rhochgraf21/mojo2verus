# verus-test: user_defined_type_invariants.rs::test_mut_nested_tup
# verus-expect: fail 2
# `#[verifier::type_invariant]` is `@wf(...)` on the struct; struct literals are `@fieldwise_init` constructors;
# `&mut x.f` arguments are `mut` arguments given `x.f`; `no_unwind` has no Mojo counterpart (dropped).
# Partial port: the tracked proof functions proof_test2/3/4 (3 of the 6 failures) have no Mojo
# counterpart (no tracked values or proof-mode &mut); the exec half has 3 failures.
# test4/test5 (`mutate_int2(&mut t.i.0, &mut t.i.1)`) are also omitted: Mojo rejects passing two
# elements of one tuple field as aliasing `mut` arguments. The port keeps 2 of the 6 failures.
@wf(0 <= self.i[0] and self.i[0] <= self.i[1] and self.i[1] <= self.j[0] and self.j[0] <= self.j[1])
@fieldwise_init
struct X(Copyable):
    var i: Tuple[UInt8, UInt8]
    var j: Tuple[UInt8, UInt8]


def mk() -> X:
    return X((UInt8(0), UInt8(4)), (UInt8(5), UInt8(20)))


def test():
    var t = mk()
    t.i[1] = 3


def test2():
    var t = mk()
    t.i[1] = 17  # FAILS


def test_ok():
    var t = mk()
    t.j[0] = 15
    t.i[1] = 10


def mutate_int(mut i: UInt8):
    pass


@ensures(i == 14 and j == 16)
def mutate_int2(mut i: UInt8, mut j: UInt8):
    i = 14
    j = 16


def test3():
    var t = mk()
    mutate_int(t.i[1])  # FAILS
