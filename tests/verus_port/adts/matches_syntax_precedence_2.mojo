# verus-test: adts.rs::matches_syntax_precedence_2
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
@requires(implies(b.isa[A](), implies(b[A].isa[A1](), b[A][A1].v == 3)))
@requires(implies(b.isa[B2](), implies(b[B2].a.isa[A1](), b[B2].a[A1].v == 3)))
def test(b: B):
    if b.isa[A]() and b[A].isa[A1]():
        prove(b[A][A1].v == 3)
    elif b.isa[B2]() and b[B2].a.isa[A1]():
        prove(b[B2].a[A1].v == 3)
