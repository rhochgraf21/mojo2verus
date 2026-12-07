from std.runtime._asyncrt import _run
__async def f(x: Int) -> Int:
    print("f body", x)
    return x + 1
__async def h() -> Int:
    var c = f(5)
    print("after create")
    var b = __await c^
    print("b", b)
    return b
def main():
    print(_run(h()))
