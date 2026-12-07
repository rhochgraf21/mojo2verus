# Untracked memory, verified: loops writing and reading a leaked allocation through a pointer argument, with
# invariants over init(p, k) and p[unsafe_offset=k]; the read-only function gets the heap by `&` (unchanged).
from std.memory import alloc, dealloc, Layout, ThinAllocation


@requires(0 <= n and n <= 100 and live(p) and cells(p) == n)
@ensures(live(p) and cells(p) == n)
@ensures(forall(Int, lambda k: implies(0 <= k and k < n, init(p, k) and p[unsafe_offset=k] == 2 * k)))
@modifies(p)
def fill_squares(p: Pointer[Int, MutUntrackedOrigin], n: Int):
    for i in range(n):
        invariant(live(p) and cells(p) == n)
        invariant(forall(Int, lambda k: implies(0 <= k and k < i, init(p, k) and p[unsafe_offset=k] == 2 * k)))
        p.unsafe_offset(i).unsafe_write(i + i)


@requires(0 <= n and n <= 100 and live(p) and cells(p) >= n)
@requires(forall(Int, lambda k: implies(0 <= k and k < n, init(p, k) and 0 <= p[unsafe_offset=k] and p[unsafe_offset=k] <= 10000)))
@ensures(result <= 1000000)
def total(p: Pointer[Int, MutUntrackedOrigin], n: Int) -> Int:
    var t = 0
    for i in range(n):
        invariant(0 <= t and t <= i * 10000)
        t += p[unsafe_offset=i]
    return t


def main():
    var layout = Layout[Int](count=10)
    var p = alloc(layout).unsafe_leak()
    fill_squares(p, 10)
    var t = total(p, 10)
    print(t)
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
