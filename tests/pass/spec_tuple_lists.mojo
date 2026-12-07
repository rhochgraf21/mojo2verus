# A spec over a returned Tuple of Lists: `result[k]` is that List's view.
@requires(n >= 0)
@ensures(len(result[0]) == n and len(result[1]) == 1 and result[1][0] == n)
def two(n: Int) -> Tuple[List[Int], List[Int]]:
    var a = List[Int]()
    var i = 0
    while i < n:
        invariant(0 <= i and i <= n and len(a) == i)
        decreases(n - i)
        a.append(i)
        i += 1
    var b = List[Int]()
    b.append(n)
    return (a^, b^)
