# Mojo's own `assert` statement (kept in the erased copy) is checked by Verus.
@requires(0 <= x and x < 100)
def f(x: Int) -> Int:
    var y = x * 2
    assert y >= x, "doubling a non-negative value"
    return y


def main():
    print(f(21))
