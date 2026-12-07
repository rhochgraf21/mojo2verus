# expect-error: is mutably borrowed by pending task
# Mojo compiles this and the appends race (observed: the final length is 1 or 2).
from std.runtime._asyncrt import TaskGroup


__async def fill(mut xs: List[Int], v: Int):
    xs.append(v)


def main():
    var xs: List[Int] = []
    var tg = TaskGroup()
    tg.create_task(fill(xs, 10))
    tg.create_task(fill(xs, 20))
    tg.wait()
    print(len(xs))
