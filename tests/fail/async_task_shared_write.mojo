# expect-error: borrowed by pending task
# A task reads xs while the creator appends to it (observed: the task sees the append).
from std.runtime._asyncrt import create_task


__async def get(xs: List[Int]) -> Int:
    return len(xs)


def main():
    var xs: List[Int] = [1]
    var t = create_task(get(xs))
    xs.append(2)
    print(t.wait())
