# An abort() that verification shows unreachable is accepted.
from std.os import abort


@requires(x >= 0 and x < 100)
def f(x: Int) -> Int:
    if x < 0:
        abort("negative")
    return x + 1


def main():
    print(f(3))
