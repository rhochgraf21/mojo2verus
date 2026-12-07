# expect-error: is not used after the await/join
# Mojo compiles this, and destroys `xs` right after its last syntactic use (the task creation): the tasks then
# read freed memory (observed: garbage in ys[0] in most runs). MOCO-771: task origins are not tracked.
from std.runtime._asyncrt import TaskGroup


__async def bump(mut out: List[Int], src: List[Int], i: Int):
    out[i] = src[i] + 1


def main():
    var xs: List[Int] = [0, 1, 2, 3, 4, 5, 6, 7]
    var ys: List[Int] = [0, 0, 0, 0, 0, 0, 0, 0]
    var tg = TaskGroup()
    for i in range(8):
        tg.create_task(bump(ys, xs, i))
    tg.wait()
    print(ys[0], ys[7])
