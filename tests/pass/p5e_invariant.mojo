# An atomic shared through an AtomicInvariant: each opening holds the permission for one atomic step and must
# keep the predicate (value <= 100).
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


@spec
def counter_inv(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 100


@requires(inv.constant() == a.id())
@ensures(result <= 100)
def bump(a: PAtomicU64, inv: AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"]) -> UInt64:
    var v: UInt64 = 0
    with open_atomic_invariant(inv) as perm:
        v = a.load(perm)
    if v < 100:
        var ok = False
        with open_atomic_invariant(inv) as perm:
            ok = a.compare_exchange(perm, v, v + 1)
    return v


def main():
    var perm = PermissionU64()
    var a = PAtomicU64(perm, 0)
    var inv = AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"](a.id(), perm^)
    var x = bump(a, inv)
    var y = bump(a, inv)
    print(x, y)
