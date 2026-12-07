# A `for` right after a `while`: the lowered `for` block must not parse as part of the loop.
@requires(0 <= n and n <= 100)
@ensures(result == 2 * n)
def twice(n: Int) -> Int:
    var i = 0
    var r = 0
    while i < n:
        invariant(0 <= i and i <= n and r == i)
        decreases(n - i)
        i += 1
        r += 1
    for k in range(n):
        invariant(r == n + k)
        r += 1
    return r


def main():
    print(twice(3))
