from std.runtime._asyncrt import TaskGroup
__async def fill(mut xs: List[Int], v: Int):
    for i in range(3):
        xs.append(v + i)
def main():
    var xs: List[Int] = []
    var ys: List[Int] = []
    var tg = TaskGroup()
    tg.create_task(fill(xs, 10))
    tg.create_task(fill(ys, 20))
    tg.wait()
    print(len(xs), len(ys), xs[0], ys[2])
