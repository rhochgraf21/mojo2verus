# expect-error: invariant
# An opening must leave the token satisfying the invariant's predicate (storing 200 breaks `value <= 100`).
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


@spec
def counter_inv(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 100


@requires(inv.constant() == a.id())
def break_it(a: PAtomicU64, inv: AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"]):
    with open_atomic_invariant(inv) as perm:
        a.store(perm, 200)


def main():
    var perm = PermissionU64()
    var a = PAtomicU64(perm, 0)
    var inv = AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"](a.id(), perm^)
    break_it(a, inv)
