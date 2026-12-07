# expect-error: invariant not satisfied
# range(0, n, 2) visits 0, 2, 4, ...: claiming the counter stays below n/2 + 1 is fine, below 1 is not.
@requires(0 <= n and n <= 100)
def f(n: Int) -> Int:
    var c = 0
    for i in range(0, n, 2):
        invariant(c < 1)
        c += 1
    return c
