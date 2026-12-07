# verus-test: atomics.rs::two_atomic_fail
# verus-expect: reject
# COMMON's `#[verifier(atomic)] external_body fn atomic_op()` has no Mojo counterpart (no user atomic functions):
# the atomic step is a load of an atomic `a` (`_ = a.load(inner)`), whose permission is the invariant's token
# (`inv(k, p) = p.patomic() == k`, `i.constant() == a.id()`); the generic `A, B: InvariantPredicate<A, u8>` and
# the `u8` token become this fixed predicate and `PermissionU64`. `non_atomic_op()` is a plain `def`;
# `proof_op()` is a `@proof def`.
# Verus: "open_atomic_invariant cannot contain more than one atomic operation".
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
def do_nothing(a: PAtomicU64, i: AtomicInvariant[AtomicCellId, PermissionU64, "pred"]):
    with open_atomic_invariant(i) as inner:
        _ = a.load(inner)
        _ = a.load(inner)


def main():
    pass
