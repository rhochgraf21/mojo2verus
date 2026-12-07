# expect-error: indexed by something other than `i`
# Task i also writes element i + 1, which task i + 1 writes too: a race.
from std.runtime._asyncrt import TaskGroup


__async def smear(mut out: List[Int], i: Int):
    out[i] = 1
    out[i + 1] = 2


def main():
    var xs: List[Int] = [0, 0, 0, 0, 0, 0, 0, 0, 0]
    var tg = TaskGroup()
    for i in range(8):
        tg.create_task(smear(xs, i))
    tg.wait()
    print(xs[8])
