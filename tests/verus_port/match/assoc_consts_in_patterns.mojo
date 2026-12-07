# verus-test: match.rs::assoc_consts_in_patterns
# verus-expect: ok
# Associated const patterns -> value patterns `case == X.SOME_CONST:`.
struct X:
    comptime SOME_CONST: UInt64 = 13


def test(x: UInt64):
    var b = False
    match x:
        case == X.SOME_CONST:
            b = True
        case _:
            pass
    prove(iff(b, x == 13))


@spec
def s1(x: UInt64) -> Bool:
    match x:
        case == X.SOME_CONST:
            return True
        case _:
            return False


def test2(x: UInt64):
    prove(iff(s1(x), x == 13))
