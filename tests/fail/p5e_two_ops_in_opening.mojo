# expect-error: more than one atomic operation
# An opening covers one atomic step: a load and a store inside one opening could interleave with other tasks.
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


@spec
def counter_inv(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 100


@requires(inv.constant() == a.id())
def incr(a: PAtomicU64, inv: AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"]):
    with open_atomic_invariant(inv) as perm:
        var v = a.load(perm)
        if v < 100:
            a.store(perm, v + 1)


def main():
    var perm = PermissionU64()
    var a = PAtomicU64(perm, 0)
    var inv = AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"](a.id(), perm^)
    incr(a, inv)
