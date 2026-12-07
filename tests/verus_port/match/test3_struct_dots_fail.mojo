# verus-test: match.rs::test3_struct_dots_fail
# verus-expect: fail 1
# `let Pair { b: z, .. } = ...` -> a one-case `match` with a partial struct pattern.
@fieldwise_init
struct Pair[A: Copyable & Deinitable, B: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Self.B


def test():
    match Pair[Bool, Bool](True, False):
        case Pair[Bool, Bool](b=z):
            prove(z)  # FAILS
