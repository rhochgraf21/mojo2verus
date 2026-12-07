# expect-error: precondition not satisfied
# Creating an invariant requires its predicate to hold for the initial token.
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant


@spec
def counter_inv(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k and p.value() <= 100


def main():
    var perm = PermissionU64()
    var a = PAtomicU64(perm, 500)
    var inv = AtomicInvariant[AtomicCellId, PermissionU64, "counter_inv"](a.id(), perm^)
    print(1)
