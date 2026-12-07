# expect-error: is mutably borrowed by pending coroutine
from std.runtime._asyncrt import _run


__async def push(mut xs: List[Int], v: Int):
    xs.append(v)


__async def f() -> Int:
    var xs: List[Int] = []
    var c = push(xs, 1)
    var d = push(xs, 2)
    __await c^
    __await d^
    return len(xs)


def main():
    print(_run(f()))
