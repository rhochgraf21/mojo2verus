# verus-test: atomics.rs::loop_fail
# verus-expect: reject
# COMMON's `#[verifier(atomic)] external_body fn atomic_op()` has no Mojo counterpart (no user atomic functions):
# the atomic step is a load of an atomic `a` (`_ = a.load(inner)`), whose permission is the invariant's token
# (`inv(k, p) = p.patomic() == k`, `i.constant() == a.id()`); the generic `A, B: InvariantPredicate<A, u8>` and
# the `u8` token become this fixed predicate and `PermissionU64`. `non_atomic_op()` is a plain `def`;
# `proof_op()` is a `@proof def`.
# Verus: "open_atomic_invariant cannot contain an 'exec' loop" (run with exec_allows_no_decreases_clause;
# the Mojo loop has no decreases either).
from m2v import PAtomicU64, PermissionU64, AtomicCellId, AtomicInvariant, open_atomic_invariant


def non_atomic_op():
    pass


@proof
def proof_op():
    pass


@spec
def pred(k: AtomicCellId, p: PermissionU64) -> Bool:
    return p.patomic() == k


@partial
@requires(i.constant() == a.id())
def do_nothing(a: PAtomicU64, i: AtomicInvariant[AtomicCellId, PermissionU64, "pred"]) -> UInt32:
    var x: UInt32 = 5
    with open_atomic_invariant(i) as inner:
        while x < 10:
            x = x + 1
    return x


def main():
    pass
