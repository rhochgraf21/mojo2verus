# verus-test: adts.rs::matches_syntax_assoc_1
# verus-expect: ok
# `enum A { A1 { v: nat }, A2 { v: nat } }` -> `Variant[A1, A2]`, `enum B { B1(A), B2 { a: A } }` -> `Variant[A, B2]`
# (`nat` -> `UInt`); `matches` -> `isa` + payload access; nested patterns -> nested `isa` tests.
from std.utils import Variant


@fieldwise_init
struct A1(Copyable):
    var v: UInt


@fieldwise_init
struct A2(Copyable):
    var v: UInt


comptime A = Variant[A1, A2]


@fieldwise_init
struct B2(Copyable):
    var a: A


comptime B = Variant[A, B2]


@proof
def test1():
    var a = ghost(A(A1(v=3)))
    prove(a.isa[A1]() and a[A1].v == 3)
    prove(a.isa[A1]() and a[A1].v == 3 and a[A1].v == 3)
    prove(a.isa[A1]() and a[A1].v == 3 and (a[A1].v == 3 or a[A1].v == 4))
    prove(a.isa[A1]() and (a[A1].v == 3 or a[A1].v == 4))
    prove(not (a.isa[A1]() and (a[A1].v == 2 or a[A1].v == 4)))
