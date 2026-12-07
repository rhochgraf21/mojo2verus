from std.runtime._asyncrt import _run


@requires(x >= 0 and x < 1000)
@ensures(result == x + 1)
__async def inc(x: Int) -> Int:
    return x + 1


@requires(len(xs) < 1000)
@ensures(len(xs) == len(old(xs)) + 1)
__async def push(mut xs: List[Int], v: Int):
    xs.append(v)


@ensures(result == 5)
__async def chain() -> Int:
    var a = __await inc(1)
    var c = inc(a)
    var b = __await c^
    return __await inc(b + 1)


@ensures(result == 2)
__async def fill() -> Int:
    var xs: List[Int] = []
    var c = push(xs, 7)
    __await c^
    __await push(xs, 8)
    return len(xs)


def main():
    print(_run(chain()))
    print(_run(fill()))
    print(_run(inc(41)))
