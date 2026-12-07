from std.runtime._asyncrt import TaskGroup


# Each task writes only its own element, so the tasks cannot race; the loop is verified sequentially.
@nonlinear
@requires(0 <= i and i < len(out) and len(out) <= 1000)
@ensures(len(out) == len(old(out)))
@ensures(out[i] == i * i and out[i] >= 0 and out[i] <= 1000000)
@ensures(forall(Int, lambda j: implies(0 <= j and j < len(out) and j != i, out[j] == old(out)[j])))
__async def square(mut out: List[Int], i: Int):
    out[i] = i * i


@requires(0 <= i and i < len(out) and len(out) == len(src) and len(out) <= 1000)
@requires(forall(Int, lambda j: implies(0 <= j and j < len(src), src[j] >= 0 and src[j] <= 1000000)))
@ensures(len(out) == len(old(out)))
@ensures(out[i] == src[i] + 1)
@ensures(forall(Int, lambda j: implies(0 <= j and j < len(out) and j != i, out[j] == old(out)[j])))
__async def bump(mut out: List[Int], src: List[Int], i: Int):
    out[i] = src[i] + 1


def main():
    var n = 8
    var xs: List[Int] = [0, 0, 0, 0, 0, 0, 0, 0]
    var tg = TaskGroup()
    for i in range(n):
        invariant(len(xs) == 8)
        invariant(forall(Int, lambda j: implies(0 <= j and j < i, xs[j] == j * j and xs[j] >= 0 and xs[j] <= 1000000)))
        tg.create_task(square(xs, i))
    tg.wait()
    prove(xs[3] == 9)
    print(xs[0], xs[3], xs[7])
    var ys: List[Int] = [0, 0, 0, 0, 0, 0, 0, 0]
    var tg2 = TaskGroup()
    for i in range(8):
        invariant(len(ys) == 8 and len(xs) == 8)
        invariant(forall(Int, lambda j: implies(0 <= j and j < 8, xs[j] >= 0 and xs[j] <= 1000000)))
        invariant(forall(Int, lambda j: implies(0 <= j and j < i, ys[j] == xs[j] + 1)))
        tg2.create_task(bump(ys, xs, i))
    tg2.wait()
    print(ys[0], ys[7], xs[1])  # xs is borrowed by the tasks: it must be used after the join (MOCO-771)
