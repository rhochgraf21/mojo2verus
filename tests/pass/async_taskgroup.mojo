from std.runtime._asyncrt import TaskGroup, create_task


@requires(len(xs) == 0 and v >= 0 and v <= 1000)
@ensures(len(xs) == 3)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 3, xs[i] == v + i)))
__async def fill(mut xs: List[Int], v: Int):
    for i in range(3):
        invariant(len(xs) == i)
        invariant(forall(Int, lambda j: implies(0 <= j and j < i, xs[j] == v + j)))
        xs.append(v + i)


@requires(len(xs) < 1000000)
@ensures(result == len(xs) * 2)
__async def double_len(xs: List[Int]) -> Int:
    return len(xs) * 2


def main():
    var xs: List[Int] = []
    var ys: List[Int] = []
    var tg = TaskGroup()
    tg.create_task(fill(xs, 10))
    tg.create_task(fill(ys, 20))
    tg.wait()
    prove(xs[0] == 10 and ys[2] == 22)
    print(len(xs), len(ys), xs[0], ys[2])
    var t = create_task(double_len(xs))
    var u = create_task(double_len(xs))
    var a = t.wait()
    var b = u.wait()
    prove(a == 6 and b == 6)
    print(a, b, create_task(double_len(ys)).wait())
    print(len(xs), len(ys))  # keep the tasks' borrowed lists alive past the joins (MOCO-771)
