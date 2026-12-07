from std.memory.alloc import alloc, dealloc, Layout


@requires(valid(p, n) and n <= 1000)
@ensures(initialized(p, n))
@ensures(forall(Int, lambda k: implies(0 <= k and k < n, p[unsafe_offset=k] == k * 2)))
def fill(p: Pointer[mut=True, Int32, _], n: Int):
    for i in range(n):
        invariant(valid(p, n))
        invariant(initialized(p, i))
        invariant(forall(Int, lambda k: implies(0 <= k and k < i, p[unsafe_offset=k] == k * 2)))
        p.unsafe_offset(i).unsafe_write(Int32(i * 2))


@requires(initialized(p, n) and n <= 1000)
@requires(forall(Int, lambda k: implies(0 <= k and k < n, p[unsafe_offset=k] >= 0 and p[unsafe_offset=k] <= 2000)))
@ensures(result >= 0)
def total(p: Pointer[mut=False, Int32, _], n: Int) -> Int:
    var s = 0
    for i in range(n):
        invariant(s >= 0 and s <= i * 2000)
        s += Int(p[unsafe_offset=i])
    return s


@requires(initialized(p, 1))
@ensures(initialized(p, 1))
@ensures(p[] == old(p[]) + 1)
@ensures(unchanged_except(p, 1))
@requires(p[] < 1000)
def bump(p: Pointer[mut=True, Int32, _]):
    p[] = p[] + 1


def main():
    var a = alloc(Layout[Int32](count=8))
    var p = a.unsafe_ptr()
    fill(p, 8)
    prove(p[unsafe_offset=3] == 6)
    print(total(p, 8), p[unsafe_offset=3], len(a), a.layout().count())
    var q = p.unsafe_offset(5)
    bump(q)
    print(q[], p[unsafe_offset=5])
    var v = p.unsafe_load[width=4]()
    print(v)
    p.unsafe_offset(4).unsafe_store(v * 2)
    print(p[unsafe_offset=4], p[unsafe_offset=7])
    dealloc(a^)
