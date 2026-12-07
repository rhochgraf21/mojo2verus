# verus-test: match.rs::test3_fails3
# verus-expect: fail 1
# `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a
# one-case `match` with a struct pattern (`mut y` -> `var y`).
@fieldwise_init
struct Pair[A: Copyable & Deinitable, B: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Self.B


def test():
    var x = Pair[Bool, Bool](True, False)
    match x:
        case Pair[Bool, Bool](a=var y, b=z):
            prove(y)
            y = False
            prove(not y)
            prove(z)  # FAILS
