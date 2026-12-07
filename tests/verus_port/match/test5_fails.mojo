# verus-test: match.rs::test5_fails
# verus-expect: fail 1
# `equal(z, t.2)` on a generic `A` -> `==` in specs; the irrefutable `let (x, y, z) = t` becomes a
# one-case `match` with a tuple pattern (Mojo cannot destructure a non-ImplicitlyCopyable element with `var`).
def test[A: Copyable & Deinitable](t: Tuple[Bool, UInt8, A]):
    match t:
        case (x, y, z):
            prove((x, y, z) == t)
            prove(x == t[0])
            prove(y == t[1])
            prove(z == t[2])
            prove(False)  # FAILS
