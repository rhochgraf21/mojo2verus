# expect-error: `return` while task
from std.runtime._asyncrt import create_task


__async def f(x: Int) -> Int:
    return x + 1


def g(c: Bool) -> Int:
    var t = create_task(f(7))
    if c:
        return 0
    return t.wait()
