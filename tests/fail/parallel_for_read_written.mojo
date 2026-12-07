# expect-error: aliasing values passed mutably
# expect-stage: mojo
from std.runtime._asyncrt import TaskGroup


__async def shift(mut out: List[Int], src: List[Int], i: Int):
    out[i] = src[i]


def main():
    var xs: List[Int] = [1, 2, 3, 4]
    var tg = TaskGroup()
    for i in range(4):
        tg.create_task(shift(xs, xs, i))
    tg.wait()
