@spec
def tri(n: Int) -> Int:
    return n * (n + 1) // 2


@requires(0 <= n and n <= 10000)
@ensures(result == tri(n - 1))
def sum_below(n: Int) -> Int:
    var s = 0
    for i in range(n):
        invariant(s == tri(i - 1))
        invariant(s <= 10000 * i)
        prove(tri(i) == tri(i - 1) + i, by=nonlinear)
        s += i
    return s
