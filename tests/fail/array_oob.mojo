# expect-error: index in bounds
def f(i: Int) -> Int:
    var a = [1, 2, 3]
    if i >= 0:
        return a[i]
    return 0
