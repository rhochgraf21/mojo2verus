# verus-test: match.rs::test1_fails
# verus-expect: fail 1
# `enum Maybe<A> { None, Some(A) }` -> `Optional`; match expressions become match statements that
# assign the result variable in every arm.
def test():
    var x = Optional[UInt64](UInt64(100))
    var i: UInt64
    match x:
        case .None:
            i = 1
        case .Some(n) if n < 10:
            i = n + 2
        case .Some(n) if n < 100:
            i = n + 3
        case .Some(n) if n < 200:
            i = n + 4
        case .Some(n):
            i = n + 5
    prove(i == 104)
    var j: UInt64 = 0
    match x:
        case .None:
            j = 1
        case .Some(hd):
            j = hd
    prove(j == 100)
    var k: UInt32
    match Optional[UInt64](UInt64(100)):
        case .None:
            j = 11
            k = 6
        case .Some(h):
            j = h + 1
            k = 7
    prove(j != 101)  # FAILS
    prove(k == 7)
