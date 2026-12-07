# expect-error: is mutably borrowed by pending task
from std.runtime._asyncrt import TaskGroup


__async def fill(mut xs: List[Int], v: Int):
    xs.append(v)


def main():
    var xs: List[Int] = []
    var tg = TaskGroup()
    tg.create_task(fill(xs, 10))
    print(len(xs))
    tg.wait()
