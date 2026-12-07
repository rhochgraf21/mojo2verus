# A call through a function value is verified: it requires the precondition of the function the value holds
# and ensures that function's postcondition. A value chosen at run time must satisfy every candidate's
# precondition, and gives the postcondition of whichever it holds.
@requires(-1000 <= x and x <= 1000)
@ensures(result == 2 * x)
def double(x: Int) -> Int:
    return x * 2


@requires(x < 1000)
@ensures(result == x + 1)
def inc(x: Int) -> Int:
    return x + 1


@requires(0 <= n and n <= 10)
@ensures(result >= 0)
def apply(n: Int, pick: Bool) -> Int:
    var f: def(x: Int) thin -> Int = double
    if pick:
        f = inc
    var r = f(n)
    prove(r == 2 * n or r == n + 1)
    return r


def main():
    var g: def(x: Int) thin -> Int = double
    var r = g(21)
    prove(r == 42)
    print(r, apply(3, True), apply(3, False))
