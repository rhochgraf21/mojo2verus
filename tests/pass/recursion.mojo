@spec
@decreases(n)
def sum_rec(n: Int) -> Int:
    if n <= 0:
        return 0
    return n + sum_rec(n - 1)


@proof
@requires(n >= 0)
@ensures(0 <= sum_rec(n) and sum_rec(n) <= n * n)
@decreases(n)
def sum_rec_bound(n: Int):
    if n > 0:
        use_lemma(sum_rec_bound(n - 1))
        prove(n + (n - 1) * (n - 1) <= n * n, by=nonlinear, requires=n > 0)


@requires(0 <= n and n <= 1000)
@ensures(result == sum_rec(n))
@decreases(n)
def sum_exec(n: Int) -> Int:
    if n == 0:
        return 0
    var r = sum_exec(n - 1)
    use_lemma(sum_rec_bound(n - 1))
    prove(r <= 1000000, by=nonlinear, requires=(r <= (n - 1) * (n - 1), 1 <= n, n <= 1000))
    return n + r
