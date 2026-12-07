# expect-error: is mutably borrowed by pending parallel tasks
from std.runtime._asyncrt import TaskGroup


__async def square(mut out: List[Int], i: Int):
    out[i] = i * i


def main():
    var xs: List[Int] = [0, 0, 0, 0]
    var tg = TaskGroup()
    for i in range(4):
        tg.create_task(square(xs, i))
    print(xs[0])
    tg.wait()
