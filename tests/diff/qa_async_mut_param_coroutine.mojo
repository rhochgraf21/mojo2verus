# Found by tests/qa/fuzz.py: a pending coroutine created inside an async function from that function's own
# `mut` argument moved the reference, so a later call with the same argument did not compile.
from std.runtime._asyncrt import _run


@requires(len(xs) < 1000)
@ensures(len(xs) == len(old(xs)) + 1)
@ensures(result == len(xs))
__async def push(mut xs: List[Int], v: Int) -> Int:
    xs.append(v)
    return len(xs)


@requires(len(xs) < 998 and k < 1000)
@ensures(result == len(old(xs)) + 4)
@ensures(len(xs) == len(old(xs)) + 2)
__async def push_twice(mut xs: List[Int], k: Int) -> Int:
    var c = push(xs, k)
    _ = __await c^
    var n = __await push(xs, k + 1)
    return n + 2


def main():
    var xs: List[Int] = [7]
    print(_run(push_twice(xs, 3)), len(xs), xs[1], xs[2])
