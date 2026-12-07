# expect-error: assertion failed
# expect-mojo: 6
@requires(0 <= x and x < 100)
def f(x: Int) -> Int:
    var y = x - 1
    assert y >= x
    return y
