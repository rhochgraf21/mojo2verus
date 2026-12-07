# expect-error: borrowed by pending coroutine
# A `ref` argument is passed by reference even for an Int: the pending coroutine would see the assignment.
from std.runtime._asyncrt import _run


async def foo(ref x: Int) -> Int:
    return x


async def bar():
    var x = 1
    var c = foo(x)
    x = 2
    var r = await c^
    print(r, x)


def main():
    _run(bar())
