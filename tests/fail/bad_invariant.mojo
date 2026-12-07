# expect-error: invariant not satisfied
def count(n: Int) -> Int:
    var i = 0
    while i < 10:
        invariant(i < 10)
        decreases(10 - i)
        i += 1
    return i
