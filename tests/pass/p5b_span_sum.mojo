# A read-only Span argument: a loop invariant over the window (the caller's List is seen through the window).
@spec
@decreases(len(s))
def total(s: List[Int]) -> int:
    if len(s) == 0:
        return 0
    return total(s[: len(s) - 1]) + s[len(s) - 1]


@requires(len(s) < 1000)
@requires(forall(Int, lambda j: implies(0 <= j and j < len(s), 0 <= s[j] and s[j] < 1000)))
@ensures(result == total(s))
def sum(s: Span[Int, _]) -> Int:
    var t = 0
    for i in range(len(s)):
        invariant(t == total(s[:i]) and t <= 1000 * i)
        prove(s[:i] == s[: i + 1][:i])
        t += s[i]
    prove(s[: len(s)] == s)
    return t


def main():
    var xs: List[Int] = [1, 2, 3, 4, 5]
    var a = sum(xs[1:4])
    print(a, sum(xs), sum(Span(xs)[3:]))
