from std.runtime._asyncrt import TaskGroup
from std.algorithm import vectorize

__async def work(mut xs: List[Int], i: Int):
    xs[i] = i * i

def main():
    var xs: List[Int] = [0, 0, 0, 0, 0, 0, 0, 0]
    var tg = TaskGroup()
    for i in range(8):
        tg.create_task(work(xs, i))
    tg.wait()
    print(xs[0], xs[3], xs[7])
    var ys: List[Int] = [0, 0, 0, 0, 0, 0, 0]
    def body[width: Int](i: Int) {mut ys}:
        for j in range(width):
            ys[i + j] = width
    vectorize[2, unroll_factor=2](7, body)
    print(ys[0], ys[3], ys[4], ys[6])
