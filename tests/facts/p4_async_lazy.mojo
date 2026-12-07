from std.runtime._asyncrt import _run
__async def fill(mut xs: List[Int], v: Int):
    xs.append(v)
__async def h() -> Int:
    var xs: List[Int] = []
    var c = fill(xs, 1)
    var n = len(xs)
    __await c^
    return n + len(xs)
def main():
    print(_run(h()))
