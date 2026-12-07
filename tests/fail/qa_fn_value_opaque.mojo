# expect-stage: verus
# expect-mojo: 20
# A call through a function value requires the precondition of the function it holds. When it may hold either
# function, the argument must satisfy both: here 500 satisfies `double`'s but not `small`'s.
@requires(-1000 <= x and x <= 1000)
@ensures(result == 2 * x)
def double(x: Int) -> Int:
    return x * 2


@requires(x < 100)
def small(x: Int) -> Int:
    return x


def choose(pick: Bool) -> Int:
    var f: def(x: Int) thin -> Int = double
    if pick:
        f = small
    return f(500)


def main():
    print(choose(False))
