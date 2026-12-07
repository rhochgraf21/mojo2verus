# expect-error: is mutably borrowed by pending coroutine
# Mojo compiles this (no origin checks on coroutines) and the read observes the pre-await list.
from std.runtime._asyncrt import _run


__async def push(mut xs: List[Int], v: Int):
    xs.append(v)


__async def f() -> Int:
    var xs: List[Int] = []
    var c = push(xs, 1)
    var n = len(xs)
    __await c^
    return n


def main():
    print(_run(f()))
