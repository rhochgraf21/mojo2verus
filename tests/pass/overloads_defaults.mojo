@requires(0 <= a and a < 1000 and 0 <= b and b < 1000 and 0 <= c and c < 1000)
@ensures(result == a + b + c)
def f(a: Int, /, b: Int = 10, *, c: Int = 100) -> Int:
    return a + b + c


@ensures(result == 1)
def g(a: Int) -> Int:
    return 1


@ensures(result == 2)
def g(a: Int, b: Int) -> Int:
    return 2


@ensures(result == 3)
def g(a: Bool) -> Int:
    return 3


def main():
    print(f(1), f(1, 2), f(1, c=3), f(1, b=2, c=3))
    var x = g(0)
    var y = g(0, 0)
    var z = g(True)
    prove(x == 1 and y == 2 and z == 3)
    print(x, y, z)
