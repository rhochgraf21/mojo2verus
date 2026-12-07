# verus-test: match.rs::test3_fails
# verus-expect: fail 1
# `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a
# one-case `match` with a struct pattern (`mut y` -> `var y`).
@fieldwise_init
struct Pair[A: Copyable & Deinitable, B: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Self.B


def test():
    match Pair[Bool, Bool](True, False):
        case Pair[Bool, Bool](a=var y, b=z):
            prove(not y)  # FAILS
            y = False
            prove(not y)
            prove(not z)
