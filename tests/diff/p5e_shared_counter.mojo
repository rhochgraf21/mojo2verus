# Four TaskGroup tasks share one atomic through an invariant (value <= 4000) and increment it with a
# compare-exchange loop; only the invariant is known after the join (`total == 4000` is not provable), and
# `mojo run` prints 4000.
from std.runtime._asyncrt import TaskGroup
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


@spec
def bounded(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 4000


@partial
@requires(inv.constant() == a.id())
__async def worker(a: PAtomicU64, inv: AtomicInvariant[AtomicCellId, PermissionU64, "bounded"]):
    for i in range(1000):
        while True:
            var v: UInt64 = 0
            with open_atomic_invariant(inv) as perm:
                v = a.load(perm)
            if v >= 4000:
                break
            var ok = False
            with open_atomic_invariant(inv) as perm:
                ok = a.compare_exchange(perm, v, v + 1)
            if ok:
                break


def main():
    var perm = PermissionU64()
    var a = PAtomicU64(perm, 0)
    var inv = AtomicInvariant[AtomicCellId, PermissionU64, "bounded"](a.id(), perm^)
    var tg = TaskGroup()
    for t in range(4):
        tg.create_task(worker(a, inv))
    tg.wait()
    var total: UInt64 = 0
    with open_atomic_invariant(inv) as perm:
        total = a.load(perm)
    prove(total <= 4000)
    print(total)
