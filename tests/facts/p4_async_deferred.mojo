from std.runtime._asyncrt import _run
__async def f(x: Int) -> Int:
    return x + 1
def g(x: Int) -> Int:
    return x
__async def h() -> Int:
    var c = f(g(5))
    var a = __await f(1)
    var b = __await c^
    return a + b
def main():
    print(_run(h()))
