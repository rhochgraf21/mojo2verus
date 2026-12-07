# verus-test: atomics.rs::assign_ok
# verus-expect: ok
# COMMON's `#[verifier(atomic)] external_body fn atomic_op()` has no Mojo counterpart (no user atomic functions):
# the atomic step is a load of an atomic `a` (`_ = a.load(inner)`), whose permission is the invariant's token
# (`inv(k, p) = p.patomic() == k`, `i.constant() == a.id()`); the generic `A, B: InvariantPredicate<A, u8>` and
# the `u8` token become this fixed predicate and `PermissionU64`. `non_atomic_op()` is a plain `def`;
# `proof_op()` is a `@proof def`.
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


def non_atomic_op():
    pass


@proof
def proof_op():
    pass


@spec
def pred(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k


@requires(i.constant() == a.id())
def do_nothing(a: PAtomicU64, i: AtomicInvariant[AtomicCellId, PermissionU64, "pred"]) -> UInt32:
    var x: UInt32 = 5
    with open_atomic_invariant(i) as inner:
        _ = a.load(inner)
        x = 7
    return x


def main():
    pass
