@spec
def triangle(n: Int) -> Int:
    return n * (n - 1) // 2


@requires(0 <= n and n <= 1000)
@ensures(result == triangle(n))
def sum_to(n: Int) -> Int:
    var s = 0
    var i = 0
    while i < n:
        invariant(0 <= i and i <= n)
        invariant(s == triangle(i))
        invariant(s <= 1000 * i)
        decreases(n - i)
        prove(triangle(i + 1) == triangle(i) + i, by=nonlinear)
        s += i
        i += 1
    return s


def main():
    print(sum_to(10))
