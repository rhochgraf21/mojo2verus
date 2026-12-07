# Phase D: swap(a, b) exchanges two places (a proof sees the exchange); any/all of a List[Bool] are verified prelude
# loops with exact specifications.
@ensures(result)
def check(a: Int, b: Int) -> Bool:
    var x = a
    var y = b
    swap(x, y)
    return x == b and y == a


def main():
    var p = 1
    var q = 3
    swap(p, q)
    print(p, q, check(4, 5))
    var flags: List[Bool] = [True, False, True]
    var t: List[Bool] = [True, True]
    print(any(flags), all(flags), all(t), any(List[Bool]()))
